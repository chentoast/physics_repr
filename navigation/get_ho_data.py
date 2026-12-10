"""Copy the Ho et al. (2022) navigation data into navigation/data/.

The navigation analyses read thirteen files from Mark Ho's value-guided-construal
repository. They are not redistributed here. Clone that repository at commit
983f2c7 into navigation/value-guided-construal (see navigation/README.md), then
run from the repository root:

    python navigation/get_ho_data.py

Pass --source to read from a clone somewhere else. Each file is checked against
the SHA-256 of the version at commit 983f2c7. The two all-navigation-trials files
(about 160 MB each unzipped) are copied still zipped. Existing files in navigation/data/
are left alone when they match and reported when they don't; use --force to
replace them.
"""

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

NAVIGATION = Path(__file__).resolve().parent
COMMIT = "983f2c778e8e5803d496254b282b39175fc47e97"

# (file in navigation/data, file in Mark's repository, SHA-256 of the JSON).
# A name ending in .zip is copied as is; the others are unzipped.
FILES = [
    ("attentiontrials-exp1.json", "experiments/exp1/data/attentiontrials.json.zip", "bda700938540a2ef859519a5e0c2c9df8ec065cf84c9f6a26d057068e9b54c4f"),
    ("attentiontrials-exp2.json", "experiments/exp2/data/attentiontrials.json.zip", "271a8b8ae761ec2e6eb2445af0706d010e33401da4bf91dce4a2e9ab56134be7"),
    ("attentiontrials-critical.json", "experiments/exp3/data/attentiontrials.json.zip", "a0b87b9bd3f855d85613ddaa7f8c4b3c0d2fa3a92867359675d128240b15e7e9"),
    ("memorytrials.json", "experiments/exp3/data/memorytrials.json.zip", "856cf2bb4180d6247b13a048d6b9dee50f08c5114b5ab54808ca8348e7c73f72"),
    ("hovering-data-trials.json", "experiments/exp4a/data/hovering-data-trials.json.zip", "5bf1a3cf2c312d646109d8b4d05cbb69fc71af93a743240c45208a91c26e78ce"),
    ("hovering-data-trials-2.json", "experiments/exp4b/data/hovering-data-trials.json.zip", "3518b3134246257f55d2d2b4587af80d7393096ea3c82b61989af2edf3dc5e23"),
    ("all-navigation-trials.json.zip", "experiments/exp4a/data/all-navigation-trials.json.zip", "172015bd3adde441d2c56685004c948256d7ea93abd74753a2010b9503358080"),
    ("all-navigation-trials-2.json.zip", "experiments/exp4b/data/all-navigation-trials.json.zip", "eb4c5c9f0fd3f0f34ab19e32cc85cc4f2f20a29f4defb0ee3b37a5b228e51bc8"),
    ("hovering-config.json", "experiments/exp4a/config.json.zip", "9d87432d35e376dffb01802c88b461ea27cc0b6aa26053270da1eb9c9d716693"),
    ("hovering-config-2.json", "experiments/exp4b/config.json.zip", "4c81a93dc260a5f8963e381462c0c494b1929003d9ed70ef597cc4777d081c3f"),
    ("mazes_0-11.json", "experiments/mazes/mazes_0-11.json", "771fccf0a14d5f8c00e4af1f467cc4ac9b2bedc92283946e08bf7d3a399fe118"),
    ("mazes_12-15.json", "experiments/mazes/mazes_12-15.json", "aea1c237b9d083c22304c88bbcfef2a6e9d0d3ae93c3372f13d9aa49638637d8"),
    ("mazes_12-15_crit_obs.json", "experiments/mazes/mazes_12-15_crit_obs.json", "d7b69ab15b1169af6ee6a952ac387cf519f9c83e9dc421a4fbf0353176474acc"),
]


def read(path):
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if len(names) != 1:
                sys.exit(f"Expected one file in {path}, found {len(names)}")
            return archive.read(names[0])
    return path.read_bytes()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=NAVIGATION / "value-guided-construal",
                        help="clone of markkho/value-guided-construal (default: %(default)s)")
    parser.add_argument("--force", action="store_true", help="replace existing files that differ")
    args = parser.parse_args()

    source = args.source.resolve()
    missing = [src for _, src, _ in FILES if not (source / src).is_file()]
    if missing:
        sys.exit(f"Missing from {source}:\n  " + "\n  ".join(missing)
                 + f"\nClone https://github.com/markkho/value-guided-construal at {COMMIT[:7]} there first.")

    output = NAVIGATION / "data"
    output.mkdir(exist_ok=True)
    conflicts = []
    for name, src, expected in FILES:
        data = read(source / src)
        if sha256(data) != expected:
            sys.exit(f"{src} does not match commit {COMMIT[:7]}. Check out that commit and try again.")
        if name.endswith(".zip"):
            data = (source / src).read_bytes()
        target = output / name
        if target.exists() and sha256(read(target)) == expected:
            print(f"up to date  {name}")
            continue
        if target.exists() and not args.force:
            conflicts.append(name)
            continue
        target.write_bytes(data)
        print(f"wrote       {name}")

    if conflicts:
        sys.exit("These files already exist and differ from Ho et al.'s version (rerun with --force to replace them):\n  "
                 + "\n  ".join(conflicts))


if __name__ == "__main__":
    main()
