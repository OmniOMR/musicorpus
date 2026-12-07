import argparse
import shutil
import sys
from pathlib import Path

from .extras import requires

NAME = "collabscore"

DESCRIPTION = "Export the CollabScore dataset into the MusiCorpus format"

OUTPUT_FOLDER_NAME = "UFAL.CollabScore"
"""What the output folder must be called.

Stated here as well as in the exporter, because this module must not import
the exporter to know it — `tests/test_cli.py` fails the build if it does.
"""


def define_parser(parser: argparse.ArgumentParser):
    parser.add_argument(
        "--collabscore",
        type=Path,
        required=True,
        help="Path to a clone of https://github.com/collabscore/dataset, "
        + "checked out at commit f40a3e1",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help=f"Path to the output folder, named '{OUTPUT_FOLDER_NAME}'",
    )
    parser.add_argument(
        "--force", action="store_true", help="Forces an overwrite of the output folder"
    )
    parser.add_argument(
        "--image-cache",
        type=Path,
        default=None,
        help="Folder to keep the page images downloaded from Gallica in, and to "
        + "take them from on the next run, instead of downloading all of them again",
    )
    parser.add_argument(
        "--skip-specification-pdf",
        action="store_true",
        help="Skips downloading musicorpus-specification.pdf into the dataset",
    )


def execute(parser: argparse.ArgumentParser, args: argparse.Namespace):
    with requires("exporters"):
        from ..exporters.collabscore.export_collabscore import export_collabscore

    input_folder = Path(args.collabscore)
    output_folder = Path(args.output)
    force = bool(args.force)
    image_cache = Path(args.image_cache) if args.image_cache is not None else None
    skip_specification_pdf = bool(args.skip_specification_pdf)

    # check the input folder
    if not (input_folder / "dataset.json").is_file():
        print(f"The input folder is not a clone of the CollabScore dataset: {input_folder}")
        sys.exit(1)

    # check output folder name
    if output_folder.name != OUTPUT_FOLDER_NAME:
        print(f"The output folder must be called '{OUTPUT_FOLDER_NAME}'.")
        sys.exit(1)

    # clear the output folder
    if output_folder.exists() and not force:
        print("The output folder already exists. Use --force to overwrite it.")
        sys.exit(1)
    if output_folder.exists() and force:
        shutil.rmtree(output_folder)

    # run the extraction process
    export_collabscore(
        input_folder=input_folder,
        output_folder=output_folder,
        image_cache=image_cache,
        skip_specification_pdf=skip_specification_pdf,
    )
