#!/usr/bin/env python3
"""Run a registered internal document parser and write the returned Markdown."""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from codex_workbench.document_parser import ParseError, call, document_service
from codex_workbench.model_catalog import configured_models
from codex_workbench.runtime import default_data_dir, default_resources_dir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resources-dir', type=Path, default=default_resources_dir())
    parser.add_argument('--data-dir', type=Path, default=default_data_dir())
    parser.add_argument('--model', required=True, help='Registered model id')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--file', type=Path)
    mode.add_argument('--verify', action='store_true', help='Parse a synthetic one-page PDF')
    args = parser.parse_args()
    matches = [m for m in configured_models(args.resources_dir / 'models/catalog.json')
               if m['id'] == args.model and document_service(m)]
    if len(matches) != 1:
        parser.error('Registered document model not found')
    try:
        result = call(matches[0], args.data_dir, file=args.file)
    except (OSError, ParseError) as exc:
        parser.exit(1, f'{args.model}: {exc}\n')
    print(result)


if __name__ == '__main__':
    main()
