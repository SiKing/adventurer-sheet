"""Pure validation helpers for character field values.

These functions have no I/O, no Discord dependency, and no database access.
They are used by the repository and the character cog to validate user input.
"""

from bot.errors import InvalidFieldError, InvalidValueError

# ---------------------------------------------------------------------------
# Field metadata — single source of truth for all field sets
# ---------------------------------------------------------------------------

# Fields the player is allowed to edit via /character edit.
# All columns except id, owner_id, created_at, updated_at.
EDITABLE_FIELDS: frozenset[str] = frozenset(
    {
        "name",
        "char_class",
        "level",
        "race",
        "background",
        "alignment",
        "strength",
        "dexterity",
        "constitution",
        "intelligence",
        "wisdom",
        "charisma",
        "armor_class",
        "speed",
        "hit_die",
        "max_hp",
        "current_hp",
        "initiative",
        "proficiency_bonus",
        "passive_perception",
        "inspiration",
        "experience_points",
    }
)

# Integer fields — value must be a valid integer string.
INTEGER_FIELDS: frozenset[str] = frozenset(
    {
        "level",
        "strength",
        "dexterity",
        "constitution",
        "intelligence",
        "wisdom",
        "charisma",
        "armor_class",
        "speed",
        "hit_die",
        "max_hp",
        "current_hp",
        "initiative",
        "proficiency_bonus",
        "passive_perception",
        "inspiration",
        "experience_points",
    }
)

# Integer fields that must be ≥ 1 (never zero or negative).
POSITIVE_INT_FIELDS: frozenset[str] = frozenset(
    {
        "level",
        "strength",
        "dexterity",
        "constitution",
        "intelligence",
        "wisdom",
        "charisma",
        "armor_class",
        "speed",
        "hit_die",
        "max_hp",
        "current_hp",
        "proficiency_bonus",
        "passive_perception",
    }
)


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------


def validate_level(value: str) -> int:
    """Parse and validate a level string. Must be an integer ≥ 1.

    Raises:
        InvalidValueError: if the value is not a positive integer.
    """
    try:
        level = int(value)
    except (ValueError, TypeError) as exc:
        raise InvalidValueError(
            f"Level must be an integer, got '{value}'."
        ) from exc
    if level < 1:
        raise InvalidValueError(f"Level must be at least 1, got {level}.")
    return level


def validate_ability_score(value: str) -> int:
    """Parse and validate an ability score string. Must be an integer ≥ 1.

    Raises:
        InvalidValueError: if the value is not a positive integer.
    """
    try:
        score = int(value)
    except (ValueError, TypeError) as exc:
        raise InvalidValueError(
            f"Ability score must be an integer, got '{value}'."
        ) from exc
    if score < 1:
        raise InvalidValueError(
            f"Ability score must be at least 1, got {score}."
        )
    return score


def validate_positive_int(field: str, value: str) -> int:
    """Parse and validate that *value* is a positive integer (> 0) for *field*.

    Raises:
        InvalidValueError: if the value is not a positive integer.
    """
    try:
        int_value = int(value)
    except (ValueError, TypeError) as exc:
        raise InvalidValueError(
            f"'{field}' must be an integer, got '{value}'."
        ) from exc
    if int_value < 1:
        raise InvalidValueError(
            f"'{field}' must be at least 1, got {int_value}."
        )
    return int_value


def validate_field_name(name: str) -> str:
    """Assert that *name* is an editable field name.

    Raises:
        InvalidFieldError: if the field is not in the editable set.
    """
    if name not in EDITABLE_FIELDS:
        raise InvalidFieldError(
            f"'{name}' is not an editable field. "
            "Read-only fields: id, owner_id, created_at, updated_at."
        )
    return name


def validate_field_value(field: str, value: str) -> str | int:
    """Validate and coerce *value* for the given *field*.

    Returns the coerced value (int for integer fields, str for string fields).

    Raises:
        InvalidFieldError: if *field* is not editable.
        InvalidValueError: if *value* fails type or range validation.
    """
    validate_field_name(field)

    if field in INTEGER_FIELDS:
        try:
            coerced = int(value)
        except (ValueError, TypeError) as exc:
            raise InvalidValueError(
                f"'{field}' requires an integer value, got '{value}'."
            ) from exc
        if field in POSITIVE_INT_FIELDS and coerced < 1:
            raise InvalidValueError(
                f"'{field}' must be at least 1, got {coerced}."
            )
        return coerced

    return value


def parse_edit_value(raw: str, current: int) -> int:
    """Parse an edit value string with optional +/- /= prefix.

    Supported formats:
        "+N"  — add N to current
        "-N"  — subtract N from current
        "=N"  — set to N (explicit absolute)
        "N"   — set to N (bare number, existing behaviour)

    Returns the new integer value.

    Raises:
        InvalidValueError: if the numeric part is not a valid integer.
    """
    raw = raw.strip()

    if raw.startswith("=") or raw.startswith("+"):
        numeric_part = raw[1:]
    elif raw.startswith("-"):
        # Could be negative literal or subtraction — handled below
        numeric_part = raw  # keep the full string; int("-3") works
    else:
        numeric_part = raw

    try:
        parsed = int(numeric_part)
    except (ValueError, TypeError) as exc:
        raise InvalidValueError(
            f"Expected an integer value, got '{raw}'."
        ) from exc

    if raw.startswith("+"):
        return current + parsed
    elif raw.startswith("-"):
        # parsed is already negative (e.g. int("-3") == -3)
        return current + parsed
    elif raw.startswith("="):
        return parsed
    else:
        return parsed


# ---------------------------------------------------------------------------
# Display / default helpers
# ---------------------------------------------------------------------------


def ability_modifier(score: int) -> int:
    """Return the D&D 5e ability modifier for a given score.

    Formula: (score - 10) // 2

    Used to compute initial derived stats at character creation time and for
    display formatting (e.g. '+3' or '-1').
    """
    return (score - 10) // 2


def proficiency_bonus(level: int) -> int:
    """Return the standard proficiency bonus for a given level.

    Formula: 2 + (level - 1) // 4

    Used to compute the initial default at character creation time only.
    """
    return 2 + (level - 1) // 4


def default_passive_perception(wisdom: int) -> int:
    """Return the default passive perception for a given Wisdom score.

    Formula: 10 + ability_modifier(wisdom)

    Used to compute the initial default at character creation time only.
    """
    return 10 + ability_modifier(wisdom)


# ---------------------------------------------------------------------------
# Combat Scores — class/race default lookup tables (5e PHB)
# ---------------------------------------------------------------------------

# Hit die by class, keyed by lowercase class name. Matched with
# `char_class.lower().startswith(name)` so multiclass strings like
# "Fighter/Wizard" match on the first class.
CLASS_DEFAULTS: dict[str, int] = {
    "barbarian": 12,
    "bard": 8,
    "cleric": 8,
    "druid": 8,
    "fighter": 10,
    "monk": 8,
    "paladin": 10,
    "ranger": 10,
    "rogue": 8,
    "sorcerer": 6,
    "warlock": 8,
    "wizard": 6,
}

# Fallback hit die for classes not in CLASS_DEFAULTS (e.g. homebrew classes).
_DEFAULT_HIT_DIE = 8

# Speed by race, keyed by lowercase race name. Matched with
# `race.lower().startswith(name)`.
RACE_DEFAULTS: dict[str, int] = {
    "dwarf": 25,
    "elf": 30,
    "halfling": 25,
    "human": 30,
    "dragonborn": 30,
    "gnome": 25,
    "half-elf": 30,
    "half-orc": 30,
    "tiefling": 30,
}

# Fallback speed for races not in RACE_DEFAULTS (e.g. homebrew races).
_DEFAULT_SPEED = 30


def default_hit_die(char_class: str) -> int:
    """Return the 5e PHB hit die for *char_class*.

    Matches via `char_class.lower().startswith(name)` so multiclass strings
    (e.g. "Fighter/Wizard") match on the first class. Falls back to 8 if no
    class name matches.

    Used to compute the initial default at character creation time only.
    """
    lowered = char_class.lower()
    for name, hit_die in CLASS_DEFAULTS.items():
        if lowered.startswith(name):
            return hit_die
    return _DEFAULT_HIT_DIE


def default_speed(race: str) -> int:
    """Return the 5e PHB walking speed (in feet) for *race*.

    Matches via `race.lower().startswith(name)`. Falls back to 30 if no race
    name matches.

    Used to compute the initial default at character creation time only.
    """
    lowered = race.lower()
    for name, speed in RACE_DEFAULTS.items():
        if lowered.startswith(name):
            return speed
    return _DEFAULT_SPEED


def default_max_hp(hit_die: int) -> int:
    """Return the default max HP at character level 1.

    Formula: HP at level 1 equals the hit die value (no CON modifier applied
    — the player can adjust via `/character edit` once creation is complete).

    Used to compute the initial default at character creation time only.
    """
    return hit_die


