"""Copy the bundled runtime's upstream license texts into the distribution."""

import importlib.metadata as md
import os
import shutil
import sys
from pathlib import Path

out = Path(os.environ["PATO_BUILD_LICENSES"])
python = Path(sys.base_prefix)
shutil.copy2(python / "LICENSE.txt", out / "Python.txt")
for name in (
    "fastapi",
    "starlette",
    "uvicorn",
    "cryptography",
    "httpx",
    "httpcore",
    "pydantic",
    "pydantic-core",
    "annotated-types",
    "annotated-doc",
    "anyio",
    "h11",
    "idna",
    "typing-extensions",
    "typing-inspection",
    "tzdata",
    "opentelemetry-api",
    "certifi",
    "click",
    "pywin32",
    "pyinstaller",
    "cffi",
    "pycparser",
    "Pillow",
    "magic-wormhole",
    "noiseprotocol",
    "Twisted",
    "spake2",
    "pynacl",
    "attrs",
    "autobahn",
    "txaio",
    "automat",
    "zope-interface",
    "incremental",
    "hyperlink",
    "constantly",
    "pyopenssl",
    "service-identity",
    "txtorcon",
    "cbor2",
    "msgpack",
    "ujson",
    "qrcode",
    "tqdm",
    "humanize",
    "colorama",
    "zipstream-ng",
    "iterable-io",
):
    dist = md.distribution(name)
    for file in dist.files or []:
        if (
            file.name.lower().startswith(("license", "licence", "copying", "notice"))
            and ".." not in file.parts
        ):
            path = Path(dist.locate_file(file))
            if path.is_file():
                dest = out / name / Path(*file.parts)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, dest)
