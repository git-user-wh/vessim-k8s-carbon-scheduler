#!/usr/bin/env python3
import csv
import argparse

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="input csv, z.b. data.csv")
    ap.add_argument("--output", required=True, help="output csv, z.b. data_modified.csv")
    ap.add_argument(
        "--block-size",
        type=int,
        required=True,
        help="anzahl zeilen pro block, z.b. 50",
    )
    ap.add_argument(
        "--values",
        required=True,
        help='kommagetrennte werte, z.b. "1,0.8,0.2"',
    )
    args = ap.parse_args()

    values = [v.strip() for v in args.values.split(",")]
    block_size = args.block_size

    with open(args.input, "r", newline="", encoding="utf-8") as fin:
        reader = csv.DictReader(fin)
        fieldnames = reader.fieldnames
        if "storage_state.soc" not in fieldnames:
            raise SystemExit("spalte 'storage_state.soc' nicht gefunden")

        rows = list(reader)

    for i, row in enumerate(rows):
        block_index = i // block_size
        if block_index < len(values):
            row["storage_state.soc"] = values[block_index]
        else:
            # wenn werte ausgehen → letzten wert weiterverwenden
            row["storage_state.soc"] = values[-1]

    with open(args.output, "w", newline="", encoding="utf-8") as fout:
        writer = csv.DictWriter(fout, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"ok: {len(rows)} zeilen geschrieben nach {args.output}")

if __name__ == "__main__":
    main()
