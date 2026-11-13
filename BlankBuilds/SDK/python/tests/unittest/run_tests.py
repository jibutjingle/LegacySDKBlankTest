import json
import subprocess
import argparse


def run_tests(file_path):
    with open(file_path) as f:
        data = json.loads(f.read())
        test_dict = data.get("nunit", {})

    for k, v in test_dict.items():
        r = subprocess.run(f"nunit3-console.exe {v}", shell=True)
        if r.returncode != 0:
            raise Exception(f"{k} fails")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run NUnit tests from a JSON file.")
    parser.add_argument(
        "file_path", help="Path to the JSON file containing test information"
    )

    args = parser.parse_args()
    run_tests(args.file_path)
