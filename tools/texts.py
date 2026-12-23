"""The mod's own words, for every language the game can be played in: French with the French ones, English with the
others. The game reads only the message file of its language (Pack/Bootup_<lang>.pack), so a text written to the English
ones alone shows as nothing anywhere else.
"""
# {English: French}. Item names stay as Archipelago has them (the client, the tracker and the YAML use those).
FR = {
    # the Archipelago Item (ap_item.py), the shops' (shop_sanity.py)
    "Archipelago Item": "Objet Archipelago",
    "Something found for the multiworld. Whoever it\nbelongs to - you or another player - Archipelago\nis sending it on "
    "its way.":
        "Un objet trouvé pour le multimonde. Qu'il soit\nà vous ou à un autre joueur, Archipelago\nl'envoie à son "
        "propriétaire.",
    "Something for the multiworld. Once it's\nbought, this shop sells {good}\nhere again.":
        "Un objet pour le multimonde. Une fois\nacheté, cette boutique revend ici :\n{good}.",
    "its own goods": "son article habituel",
    # the runes (rune_items.py: those the game itself has no words for)
    "Ancient Sheikah explosive technology,\nimproved. Its bombs are more powerful\nand can be used again sooner.":
        "Une version améliorée des bombes sheikah :\nleur explosion est plus puissante et elles\nse rechargent plus vite.",
    "Ancient Sheikah technology that can stop\nan object's motion for a short time.\nImproved: it can now stop enemies "
    "too.":
        "L'antique technologie sheikah qui fige\nles objets pendant un temps limité.\nAméliorée, elle fige aussi les "
        "ennemis.",
    "Ancient Sheikah technology that lets you\nlift and move metallic objects, even\nones hidden under water.":
        "L'antique technologie sheikah qui permet\nde soulever et de déplacer les objets\nmétalliques, même sous l'eau.",
    "Ancient Sheikah technology that senses\nnearby shrines. Its signal grows stronger\nthe closer you are.":
        "L'antique technologie sheikah qui détecte\nles sanctuaires proches. Son signal\ns'intensifie à leur approche.",
    "Ancient Sheikah technology, improved. It\ncan now seek out anything you've added\nto your Hyrule Compendium.":
        "L'antique technologie sheikah, améliorée.\nElle peut chercher tout ce qui figure\ndans votre encyclopédie.",
    # a check's item when it's yours (own_items.py: what the game has no words for)
    "Weapon Slot": "Emplacement d'arme",
    "Bow Slot": "Emplacement d'arc",
    "Shield Slot": "Emplacement de bouclier",
    "Room for one more weapon in your pouch.": "Une place de plus pour une arme\ndans votre sacoche.",
    "Room for one more bow in your pouch.": "Une place de plus pour un arc\ndans votre sacoche.",
    "Room for one more shield in your pouch.": "Une place de plus pour un bouclier\ndans votre sacoche.",
    "{item} (full set)": "{item} (ensemble)",
    "{item} ({shrine})": "{item} ({shrine})",
    "{item} rupees": "{item} rubis",
    "Straight into your wallet.": "Directement dans votre bourse.",
    "{item} +": "{item} +",
    "The sword that seals the darkness\ngrows stronger.": "La lame purificatrice gagne\nen puissance.",
    "A Divine Beast all your own. It comes\nwhen you call it from the Sheikah Slate.":
        "Votre propre créature divine. Elle vient\nquand vous l'appelez depuis la tablette\nsheikah.",
    "Map: {item}": "Carte de la {item}",
    "This region is now open to you.": "Cette région vous est désormais ouverte.",
    "Full Recovery": "Guérison complète",
    "Fills your hearts, at once or the next\ntime you're hurt.": "Remplit tous vos cœurs, tout de suite ou\nà votre prochaine blessure.",
    "Triforce Shard": "Éclat de Triforce",
    "A piece of the Triforce. Gather enough of\nthem to win.": "Un fragment de la Triforce. Réunissez-en\nassez pour gagner.",
    # the quest log (quest_log.py)
    "Archipelago Hints": "Indices Archipelago",
    "Archipelago Goal": "Objectif Archipelago",
    "Connect to the multiworld to see your hints.": "Connectez-vous au multimonde pour voir vos indices.",
    "Connect to the multiworld to see your goal.": "Connectez-vous au multimonde pour voir votre objectif.",
    "Multiworld": "Multimonde",
    "The multiworld is complete.": "Le multimonde est terminé.",
    # the banners (give_trigger.py)
    "You got {item}!": "Vous avez obtenu : {item} !",
    "The region of {item} is now open!": "La région de la {item} vous est ouverte !",
    "The sanctum is sealed. Return when your goal is complete.":
        "Le sanctuaire est scellé. Revenez une fois votre objectif atteint.",
    "A thunderstorm is rolling in!": "Un orage approche !",
    "Night has fallen...": "La nuit est tombée...",
    "A blizzard is sweeping in!": "Un blizzard se lève !",
    "The skies have opened up!": "Des trombes d'eau s'abattent !",
    "Warping is now disabled": "La téléportation est désactivée",
    "Saving is now disabled": "La sauvegarde est désactivée",
    "Eating is now disabled": "Vous ne pouvez plus manger",
    "Ouch! Half your hearts are gone": "Aïe ! La moitié de vos cœurs a disparu",
    "50 rupees went missing...": "50 rubis ont disparu...",
    "You're being whisked away!": "Vous voilà emporté ailleurs !",
    "Your hearts are fully restored": "Tous vos cœurs sont restaurés",
    "A heat wave is scorching Hyrule!": "Une canicule s'abat sur Hyrule !",
    "A cold snap is freezing Hyrule!": "Une vague de froid gèle Hyrule !",
    "The air is hot enough to burn!": "L'air est brûlant !",
    "A thick fog is rolling in...": "Un épais brouillard se lève...",
    "Darkness is falling over Hyrule...": "Les ténèbres tombent sur Hyrule...",
    "Bokoblins are on the prowl!": "Des Bokoblins rôdent !",
    "Moblins are on the prowl!": "Des Moblins rôdent !",
    "Lynels are on the hunt!": "Des Lynels sont en chasse !",
    "A thief went through your pouch!": "Un voleur a fouillé votre sacoche !",
    "The Blood Moon is rising...": "La lune de sang se lève...",
}


def tr(lang, text, **names):
    """the mod's text in that language, its {names} filled in"""
    assert text in FR, f"no French for {text!r}"
    return (FR[text] if lang.endswith("fr") else text).format(**names)
