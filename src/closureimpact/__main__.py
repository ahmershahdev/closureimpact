import argparse
import json
from pathlib import Path

from closureimpact.psx_study import estimate_iqbal_day as estimate_iqbal_day


def main() -> None:
    parser = argparse.ArgumentParser(description="Estimate abnormal volume around PSX Iqbal Day")
    parser.add_argument("csv", type=Path, help="Local Ready Market CSV with date,volume columns")
    args = parser.parse_args()
    try:
        result = estimate_iqbal_day(args.csv)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
