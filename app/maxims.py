import random

MAXIMS = [
    ("You have power over your mind, not outside events.", "Marcus Aurelius"),
    ("We suffer more often in imagination than in reality.", "Seneca"),
    ("First say to yourself what you would be; then do what you have to do.", "Epictetus"),
    ("The impediment to action advances action. What stands in the way becomes the way.", "Marcus Aurelius"),
    ("Luck is what happens when preparation meets opportunity.", "Seneca"),
    ("It is not that we have a short time to live, but that we waste much of it.", "Seneca"),
    ("No man is free who is not master of himself.", "Epictetus"),
    ("If it is not right, do not do it; if it is not true, do not say it.", "Marcus Aurelius"),
]

REVENGE_WARNING = ("Revenge trades are a reaction, not a decision. "
                   "Close the chart. Return when the next setup meets your written rules.")


def random_maxim(rng: random.Random | None = None) -> dict:
    text, author = (rng or random).choice(MAXIMS)
    return {"text": text, "author": author}
