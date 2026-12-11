"""Explicit prepare, profile, train and export commands; no automatic GPU jobs."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("prepare", "profile", "preflight", "train"):
        command_parser = commands.add_parser(command)
        command_parser.add_argument("--config", required=True)
    export_parser = commands.add_parser("export")
    export_parser.add_argument("--run", required=True)
    export_parser.add_argument("--output", required=True)
    export_parser.add_argument("--checkpoint")
    export_parser.add_argument("--merge", action="store_true")
    args = parser.parse_args()
    if args.command == "prepare":
        from training.prepare import prepare

        result = prepare(args.config)
    elif args.command == "profile":
        from training.profile import profile

        result = profile(args.config)
    elif args.command == "train":
        from training.guard import guarded_train

        result = guarded_train(args.config)
    elif args.command == "preflight":
        from training.formatting import training_config
        from training.guard import preflight

        result = preflight(training_config(args.config))
    else:
        from training.export import export

        result = export(
            args.run, args.output, checkpoint=args.checkpoint, merge=args.merge
        )
    print(result)


if __name__ == "__main__":
    main()
