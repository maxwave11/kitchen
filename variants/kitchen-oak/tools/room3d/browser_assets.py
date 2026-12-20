"""Install the versions used by the viewer and map their CDN URLs to local files."""

import base64
import hashlib
import io
import shutil
import tarfile
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.request import urlopen

VENDOR = Path(__file__).resolve().parents[2] / "viewer" / "vendor"
NPM_CDN = "https://cdn.jsdelivr.net/npm/"
WEIGHTS_CDN = "https://cdn.jsdelivr.net/gh/pissang/oidn-webgpu@main/weights/"
WEIGHTS_SOURCE = "https://cdn.jsdelivr.net/gh/pissang/oidn-webgpu@6a32e90ef686fc974980732a40613241b6bc4718/weights/"

# SHA-512 digests are the package versions' integrity values from registry.npmjs.org.
PACKAGES = {
    "three@0.187.0": "Qiu7R+Cmh8CstZsY1uJOSWnVlfo7ZtNLV7mF8Jltk3LB3AtDu9cRZlcnRKkAk8Y4z6KKw35z7Y7Urd7jWY8etA==",
    "three@0.169.0": "Ed906MA3dR4TS5riErd4QBsRGPcx+HBDX2O5yYE5GqJeFQTPU+M56Va/f/Oph9X7uZo3W3o4l2ZhBZ6f6qUv0w==",
    "@shoelace-style/shoelace@2.20.1": "FSghU95jZPGbwr/mybVvk66qRZYpx5FkXL+vLNpy1Vp8UsdwSxXjIHE3fsvMbKWTKi9UFfewHTkc5e7jAqRYoQ==",
    "three-mesh-bvh@0.9.18": "S76hOBnsSG4jsuEyCu98K63klONG4NwJANabPY1LUD5l7oUgu2xtKC0IwnX/XyPzo4YZ1D7ZU+gHVA479UdQmA==",
    "three-gpu-pathtracer@0.0.28": "Ybfa6qpRIU2QP4EXQJaawYZzVN4raSFqsr9qhXXVSiCi59fjef0pyyXztYYWqAnX7bweKmD70p2xMEWehl019A==",
    "oidn-webgpu@0.6.0": "d7pxvTvaJhzcKaVxKCueBLOmeinaTbNuf2qiXIV29LZgoaXpkZ86M9V9PplOnltPqTUfZ0MAx4Bn0Z+sPVfFUw==",
}
WEIGHTS = {
    "rt_hdr_alb_nrm_small.tza": "980ea307e7825cae23ed8b1addf8de62ece84b61094795a5631ebf1c91b2e1a7",
    "rt_hdr_alb_nrm.tza": "e586ef2ff48d7fbb7611986405220ed8fc5c13ca79bfc40be4dc742fbf959e1a",
    "rt_hdr_calb_cnrm_large.tza": "08130cdc4f33b7a513d0073757f089ac830f900613bb5bad72ca42c52b934465",
    "LICENSE.txt": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
}


def localize(data):
    """Use each local distribution when installed. Keep CDN URLs for other packages."""
    for package in PACKAGES:
        if (VENDOR / package).is_dir():
            data = data.replace(f"{NPM_CDN}{package}/".encode(), f"/vendor/{package}/".encode())
    if (VENDOR / "oidn-weights").is_dir():
        data = data.replace(WEIGHTS_CDN.encode(), b"/vendor/oidn-weights/")
    return data


def download(url):
    print(f"Downloading {url}", flush=True)
    with urlopen(url, timeout=60) as response:
        return response.read()


def install_package(package, checksum, directory):
    name, version = package.rsplit("@", 1)
    filename = f"{name.rsplit('/', 1)[-1]}-{version}.tgz"
    data = download(f"https://registry.npmjs.org/{name}/-/{filename}")
    if hashlib.sha512(data).digest() != base64.b64decode(checksum):
        raise ValueError(f"{package}: checksum mismatch")
    # Windows reserves AUX even with an extension. Rename the module and its references together.
    patch_aux_name = package == "three-gpu-pathtracer@0.0.28"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            root, *parts = PurePosixPath(entry.name).parts
            if root != "package" or not parts or any(p == ".." or "\\" in p or ":" in p for p in parts):
                raise ValueError(f"{package}: invalid archive path {entry.name!r}")
            if patch_aux_name and parts == ["src", "webgpu", "nodes", "aux.wgsl.js"]:
                parts[-1] = "auxiliary.wgsl.js"
            path = directory.joinpath(*parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(entry) as source, path.open("wb") as output:
                if patch_aux_name and path.suffix == ".js":
                    output.write(source.read().replace(b"/aux.wgsl.js", b"/auxiliary.wgsl.js"))
                else:
                    shutil.copyfileobj(source, output)


def install_weights(directory):
    for name, checksum in WEIGHTS.items():
        data = download(WEIGHTS_SOURCE + name)
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError(f"{name}: checksum mismatch")
        (directory / name).write_bytes(data)


def install(folder, install_files, *args):
    target = VENDOR / folder
    if target.is_dir():
        print(f"Already installed: {folder}")
        return
    VENDOR.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".setup-", dir=VENDOR) as staging:
        directory = Path(staging) / "package"
        directory.mkdir()
        install_files(*args, directory)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            directory.rename(target)
        except FileExistsError:
            if not target.is_dir():
                raise


if __name__ == "__main__":
    for package, checksum in PACKAGES.items():
        install(package, install_package, package, checksum)
    install("oidn-weights", install_weights)
