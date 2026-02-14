from __future__ import annotations

import argparse
import subprocess


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--message", default="Update writeup")
    ap.add_argument("--path", default="writeups")
    args = ap.parse_args()

    subprocess.run(["git", "add", args.path], check=True)
    subprocess.run(["git", "commit", "-m", args.message], check=True)


if __name__ == "__main__":
    main()
