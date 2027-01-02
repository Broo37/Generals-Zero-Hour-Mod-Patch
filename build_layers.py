"""Prints docs/layers.md from tools/layers.py: where each piece of our work belongs."""
import os

from tools import layers

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "layers.md")


def main():
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(layers.page())
    total = layers.counts()
    print("docs/layers.md: " + ", ".join("%s %d" % (home, total[home]) for home in layers.HOMES))


if __name__ == "__main__":
    main()
