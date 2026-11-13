import argparse

import os
import PyInstaller.__main__
import shutil


def build(distpath="dist"):
    PyInstaller.__main__.run(
        [
            os.path.join(os.path.dirname(__file__), "run_profile.spec"),
            "--clean",
            "--noconfirm",
            "--distpath",
            distpath,
        ]
    )
    shutil.copy(
        os.path.join(distpath, "progressbar", "progressbar.exe"),
        os.path.join(distpath, "run_profile", "progressbar.exe"),
    )
    # shutil.copy(
    #     os.path.join(distpath, "progressbar", "progressbar.exe.manifest"),
    #     os.path.join(distpath, "run_profile", "progressbar.exe.manifest"),
    # )
    print("remove progressbar")
    shutil.rmtree(os.path.join(distpath, "progressbar"))

    shutil.copytree(
        os.path.join(os.path.dirname(__file__), "resources"),
        os.path.join(distpath, "run_profile", "resources"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--distpath", default="dist")
    args = parser.parse_args()
    build(args.distpath)
