"""Command line access to the headless map processor."""
import argparse
from pathlib import Path
from .i18n import DEFAULT_LANGUAGE, LANGUAGES
from . import __version__, save, select_file, set_language, vectorize_file


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m MapPointCore",
        description="Trace a map or select a region in original pixel coordinates.")
    parser.add_argument("--version", action="version", version="MapPointCore " + __version__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="new .json, .svg, .html or .js file")
    parser.add_argument("--at", type=int, nargs=2, metavar=("X", "Y"))
    parser.add_argument("--mode", choices=("color", "hatch"))
    parser.add_argument("--language", choices=tuple(LANGUAGES), default=DEFAULT_LANGUAGE)
    parser.add_argument("--include-black", action="store_true", help="allow picking and tracing black ink")
    parser.add_argument("--force", action="store_true", help="replace an existing output file")
    args = parser.parse_args(argv)
    if args.mode and args.at is None:
        parser.error("--mode requires --at X Y")
    if args.output.resolve() == args.source.resolve() or (
        args.output.exists() and args.source.exists() and args.output.samefile(args.source)
    ):
        parser.error("Choose an output different from the source")
    if args.output.exists() and not args.force:
        parser.error("Output already exists. Use --force to replace it")
    set_language(args.language)
    try:
        if args.at is None:
            result = vectorize_file(args.source, exclude_black=not args.include_black)
        else:
            result = select_file(args.source, *args.at, mode=args.mode or "color", exclude_black=not args.include_black)
        save(result, args.output)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    print(f"{len(result.contours)} contours -> {args.output}")


if __name__ == "__main__":
    main()
