import argparse

from doudizhu.game import play


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="单机斗地主")
    parser.add_argument(
        "--auto",
        action="store_true",
        help="自动运行（人类玩家由 AI 托管，无需交互）",
    )
    args = parser.parse_args()
    play(auto=args.auto)
