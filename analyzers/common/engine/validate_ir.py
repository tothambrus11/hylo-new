"""Validate a facts file against ../ir.schema.json: python3 -m engine.validate_ir FILE"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    import jsonschema
    schema = json.load(open(os.path.join(HERE, "ir.schema.json")))
    v = jsonschema.Draft202012Validator(schema)
    bad = 0
    n = 0
    for path in argv:
        for ln, line in enumerate(open(path), 1):
            if not line.strip():
                continue
            n += 1
            errs = list(v.iter_errors(json.loads(line)))
            if errs:
                bad += 1
                best = jsonschema.exceptions.best_match(errs)
                print(f"{path}:{ln}: {best.message[:300]} at {list(best.absolute_path)}")
    print(f"{n} facts, {bad} invalid")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
