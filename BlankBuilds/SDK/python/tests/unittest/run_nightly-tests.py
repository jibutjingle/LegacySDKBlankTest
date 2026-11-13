import os

from run_tests import run_tests

if __name__ == "__main__":
    run_tests(os.path.join(os.path.dirname(__file__), "nightly-test-list.json"))
