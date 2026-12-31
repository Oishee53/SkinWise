from typing import Any

import pytest

from app.domain.safety_outcome import Exclusions, IngredientTag, Outcome
from app.domain.safety_rules import (
    RULES,
    RULES_BY_ID,
    RULES_VERSION,
    WARNING_SIGN_RULE,
    Answer,
    Condition,
    ConditionsAnswer,
    HealthAnswers,
    MissingAnswers,
    SkipNotAllowed,
    WarningSign,
    evaluate,
)

YES, NO, SKIP = Answer.YES, Answer.NO, Answer.SKIP
HEALTH_NO = HealthAnswers(NO, NO, NO, NO, NO, ConditionsAnswer())
HEALTH_FIELDS: dict[str, Any] = {
    "pregnant": NO,
    "prescription": NO,
    "isotretinoin_now": NO,
    "isotretinoin_finished": NO,
    "procedure": NO,
    "conditions": ConditionsAnswer(),
}

EMERGENCY_SIGNS = [
    (WarningSign.FACE_SWELLING, "R-EMG-01"),
    (WarningSign.BREATHING, "R-EMG-02"),
    (WarningSign.EYE_INJURY, "R-EMG-03"),
    (WarningSign.FAINT_WITH_SWELLING, "R-EMG-04"),
    (WarningSign.BLISTERING_RASH, "R-EMG-05"),
    (WarningSign.NON_FADING_RASH, "R-EMG-06"),
    (WarningSign.HOT_SWOLLEN_WITH_FEVER, "R-EMG-07"),
]
DERMATOLOGIST_SIGNS = [
    (WarningSign.PAINFUL_SWELLING_OR_FEVER, "R-DERM-01"),
    (WarningSign.FAST_SPREADING_RASH, "R-DERM-02"),
    (WarningSign.CHANGED_MOLE, "R-DERM-03"),
    (WarningSign.DEEP_PAINFUL_SPOTS, "R-DERM-04"),
    (WarningSign.ACNE_NOT_BETTER, "R-DERM-05"),
]


def all_no() -> dict[WarningSign, Answer]:
    return {sign: NO for sign in WarningSign}


def with_yes(*signs: WarningSign) -> dict[WarningSign, Answer]:
    return {**all_no(), **{sign: YES for sign in signs}}


def health(
    *,
    pregnant: Answer = NO,
    prescription: Answer = NO,
    isotretinoin_now: Answer = NO,
    isotretinoin_finished: Answer = NO,
    procedure: Answer = NO,
    conditions: ConditionsAnswer | None = None,
) -> HealthAnswers:
    return HealthAnswers(
        pregnant,
        prescription,
        isotretinoin_now,
        isotretinoin_finished,
        procedure,
        conditions or ConditionsAnswer(),
    )


def conditions(*selected: Condition) -> ConditionsAnswer:
    return ConditionsAnswer(selected=frozenset(selected))


# 1 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("sign", list(WarningSign))
def test_a_missing_warning_sign_is_an_error_never_no(sign: WarningSign) -> None:
    answers = all_no()
    del answers[sign]

    with pytest.raises(MissingAnswers):
        evaluate(answers, HEALTH_NO)


def test_no_warning_signs_at_all_is_an_error() -> None:
    with pytest.raises(MissingAnswers):
        evaluate({}, HEALTH_NO)


def test_missing_health_answers_are_an_error_when_nothing_stops() -> None:
    with pytest.raises(MissingAnswers):
        evaluate(all_no(), None)


def test_a_partial_set_with_a_yes_is_a_stop() -> None:
    result = evaluate({WarningSign.FACE_SWELLING: YES}, None)

    assert result.outcome is Outcome.EMERGENCY
    assert result.rule_ids == ("R-EMG-01",)
    assert result.partial is True


def test_a_partial_set_without_a_yes_is_refused() -> None:
    with pytest.raises(MissingAnswers):
        evaluate({WarningSign.FACE_SWELLING: NO, WarningSign.CHANGED_MOLE: NO}, None)


def test_a_full_set_with_a_yes_is_a_stop_even_without_health_answers() -> None:
    result = evaluate(with_yes(WarningSign.CHANGED_MOLE), None)

    assert result.outcome is Outcome.SEE_DERMATOLOGIST
    assert result.partial is False


# 3 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("sign", list(WarningSign))
def test_skipping_a_warning_sign_is_refused(sign: WarningSign) -> None:
    answers = all_no()
    answers[sign] = SKIP

    with pytest.raises(SkipNotAllowed):
        evaluate(answers, HEALTH_NO)


def test_skipping_a_warning_sign_is_refused_even_next_to_a_yes() -> None:
    answers = with_yes(WarningSign.FACE_SWELLING)
    answers[WarningSign.CHANGED_MOLE] = SKIP

    with pytest.raises(SkipNotAllowed):
        evaluate(answers, None)


def test_taking_isotretinoin_now_cannot_be_skipped() -> None:
    with pytest.raises(SkipNotAllowed):
        evaluate(all_no(), health(isotretinoin_now=SKIP))


# 4 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "question", ["pregnant", "prescription", "isotretinoin_finished", "procedure"]
)
def test_skipping_a_health_question_counts_as_yes(question: str) -> None:
    skipped = evaluate(all_no(), HealthAnswers(**{**HEALTH_FIELDS, question: SKIP}))
    answered_yes = evaluate(all_no(), HealthAnswers(**{**HEALTH_FIELDS, question: YES}))

    assert skipped == answered_yes
    assert skipped.outcome is Outcome.PROCEED_WITH_CAUTION


def test_skipping_the_condition_question_applies_both_condition_rules_and_never_perioral() -> None:
    result = evaluate(all_no(), health(conditions=ConditionsAnswer(skipped=True)))

    assert result.outcome is Outcome.PROCEED_WITH_CAUTION
    assert result.rule_ids == ("R-COND-01", "R-COND-02")
    assert "R-DERM-08" not in result.rule_ids


def test_a_condition_answer_cannot_be_skipped_and_selected_at_once() -> None:
    with pytest.raises(ValueError, match="skipped"):
        ConditionsAnswer(selected=frozenset({Condition.ECZEMA}), skipped=True)


# 5 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(("sign", "rule_id"), EMERGENCY_SIGNS)
def test_each_emergency_sign_alone_gives_emergency(sign: WarningSign, rule_id: str) -> None:
    result = evaluate(with_yes(sign), HEALTH_NO)

    assert result.outcome is Outcome.EMERGENCY
    assert result.rule_ids == (rule_id,)


@pytest.mark.parametrize(("sign", "rule_id"), EMERGENCY_SIGNS + DERMATOLOGIST_SIGNS)
def test_each_warning_sign_rule_stays_quiet_when_the_answer_is_no(
    sign: WarningSign, rule_id: str
) -> None:
    result = evaluate(all_no(), HEALTH_NO)

    assert result.outcome is Outcome.PROCEED
    assert rule_id not in result.rule_ids
    assert result.rule_ids == ()
    assert result.exclusions == Exclusions()


# 6 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(("sign", "rule_id"), DERMATOLOGIST_SIGNS)
def test_each_dermatologist_sign_alone_gives_see_dermatologist(
    sign: WarningSign, rule_id: str
) -> None:
    result = evaluate(with_yes(sign), HEALTH_NO)

    assert result.outcome is Outcome.SEE_DERMATOLOGIST
    assert result.rule_ids == (rule_id,)


@pytest.mark.parametrize("pregnant", [YES, SKIP])
def test_isotretinoin_with_a_possible_pregnancy_is_a_stop(pregnant: Answer) -> None:
    result = evaluate(all_no(), health(isotretinoin_now=YES, pregnant=pregnant))

    assert result.outcome is Outcome.SEE_DERMATOLOGIST
    assert result.rule_ids == ("R-DERM-06",)


def test_not_taking_isotretinoin_now_passes() -> None:
    assert "R-DERM-06" not in evaluate(all_no(), health(isotretinoin_now=NO)).rule_ids


def test_isotretinoin_never_weakens_another_stop() -> None:
    sign = evaluate(with_yes(WarningSign.DEEP_PAINFUL_SPOTS), health(isotretinoin_now=YES))
    perioral = evaluate(
        all_no(),
        health(isotretinoin_now=YES, conditions=conditions(Condition.PERIORAL_DERMATITIS)),
    )

    assert (sign.outcome, sign.rule_ids) == (Outcome.SEE_DERMATOLOGIST, ("R-DERM-04",))
    assert (perioral.outcome, perioral.rule_ids) == (Outcome.SEE_DERMATOLOGIST, ("R-DERM-08",))


def test_perioral_dermatitis_gives_see_dermatologist() -> None:
    result = evaluate(all_no(), health(conditions=conditions(Condition.PERIORAL_DERMATITIS)))

    assert result.outcome is Outcome.SEE_DERMATOLOGIST
    assert result.rule_ids == ("R-DERM-08",)


def test_eczema_with_perioral_dermatitis_is_still_a_stop() -> None:
    both = conditions(Condition.ECZEMA, Condition.PERIORAL_DERMATITIS)

    result = evaluate(all_no(), health(conditions=both))

    assert result.outcome is Outcome.SEE_DERMATOLOGIST
    assert "R-DERM-08" in result.rule_ids


def test_eczema_and_rosacea_without_perioral_dermatitis_is_not_a_stop() -> None:
    result = evaluate(all_no(), health(conditions=conditions(Condition.ECZEMA, Condition.ROSACEA)))

    assert result.outcome is Outcome.PROCEED_WITH_CAUTION
    assert "R-DERM-08" not in result.rule_ids


# 7 ---------------------------------------------------------------------------------------


def test_emergency_and_dermatologist_together_give_emergency() -> None:
    answers = with_yes(WarningSign.CHANGED_MOLE, WarningSign.FACE_SWELLING)

    result = evaluate(answers, health(isotretinoin_now=YES, pregnant=YES))

    assert result.outcome is Outcome.EMERGENCY
    assert result.rule_ids == ("R-EMG-01", "R-DERM-03", "R-DERM-06")


def test_a_stop_ends_the_check_so_no_caution_rule_is_listed_with_it() -> None:
    result = evaluate(with_yes(WarningSign.CHANGED_MOLE), health(pregnant=YES))

    assert result.rule_ids == ("R-DERM-03",)
    assert result.exclusions == Exclusions()


# 8 ---------------------------------------------------------------------------------------

PREGNANCY_TAGS = {
    IngredientTag.RETINOID,
    IngredientTag.HYDROQUINONE,
    IngredientTag.SALICYLIC_ACID,
    IngredientTag.BENZOYL_PEROXIDE,
    IngredientTag.EXFOLIATING_ACID,
    IngredientTag.PREGNANCY_AVOID,
}


def test_pregnancy_excludes_the_listed_tags_and_sets_preferences() -> None:
    result = evaluate(all_no(), health(pregnant=YES))

    assert result.outcome is Outcome.PROCEED_WITH_CAUTION
    assert result.rule_ids == ("R-PREG-01", "R-PREG-02", "R-PREG-03", "R-PREG-04")
    assert result.exclusions.excluded_tags == PREGNANCY_TAGS
    assert result.exclusions.prefer_mineral_sunscreen is True
    assert result.exclusions.prefer_pregnancy_preferred is True
    assert result.exclusions.no_targeted_actives is False
    assert (
        "Ask your doctor before using a new product if you are pregnant, breastfeeding or trying"
        in (result.exclusions.notes)
    )


def test_the_pregnancy_preference_rule_excludes_nothing() -> None:
    effect = RULES_BY_ID["R-PREG-04"].effect

    assert effect.excluded_tags == frozenset()
    assert effect.no_targeted_actives is False
    assert effect.prefer_pregnancy_preferred is True


@pytest.mark.parametrize("finished", [NO, YES, SKIP])
def test_taking_isotretinoin_now_means_gentle_products_only(finished: Answer) -> None:
    result = evaluate(all_no(), health(isotretinoin_now=YES, isotretinoin_finished=finished))

    assert result.outcome is Outcome.PROCEED_WITH_CAUTION
    # Not R-ISO-01 as well: "you finished it" is wrong for someone who takes it now.
    assert result.rule_ids == ("R-ISO-02",)
    assert result.exclusions.excluded_tags == {
        IngredientTag.EXFOLIATING_ACID,
        IngredientTag.SALICYLIC_ACID,
        IngredientTag.RETINOID,
        IngredientTag.BENZOYL_PEROXIDE,
        IngredientTag.FRAGRANCE,
        IngredientTag.DRYING_CLEANSING_AGENT,
    }
    assert result.exclusions.no_targeted_actives is True
    assert result.exclusions.gentle_only is True
    notes = " ".join(result.exclusions.notes)
    assert "SPF 30" in notes and "lip balm" in notes and "doctor who prescribed" in notes


def test_gentle_only_stays_when_another_caution_is_added() -> None:
    result = evaluate(all_no(), health(isotretinoin_now=YES, procedure=YES))

    assert result.rule_ids == ("R-ISO-02", "R-PROC-01")
    assert result.exclusions.gentle_only is True


def test_isotretinoin_in_the_last_12_months_excludes_acids_and_retinoids() -> None:
    result = evaluate(all_no(), health(isotretinoin_finished=YES))

    assert result.rule_ids == ("R-ISO-01",)
    assert result.exclusions.excluded_tags == {
        IngredientTag.EXFOLIATING_ACID,
        IngredientTag.SALICYLIC_ACID,
        IngredientTag.RETINOID,
    }


def test_a_prescribed_skin_product_means_basics_only_and_ask_your_prescriber() -> None:
    result = evaluate(all_no(), health(prescription=YES))

    assert result.rule_ids == ("R-RX-01",)
    assert result.exclusions.no_targeted_actives is True
    assert result.exclusions.excluded_tags == frozenset()
    assert "Ask your prescriber" in " ".join(result.exclusions.notes)


def test_a_recent_procedure_means_no_targeted_actives() -> None:
    result = evaluate(all_no(), health(procedure=YES))

    assert result.rule_ids == ("R-PROC-01",)
    assert result.exclusions.no_targeted_actives is True
    assert result.exclusions.excluded_tags == frozenset()


@pytest.mark.parametrize("condition", [Condition.ECZEMA, Condition.ROSACEA])
def test_eczema_or_rosacea_excludes_acids_retinoids_and_fragrance(condition: Condition) -> None:
    result = evaluate(all_no(), health(conditions=conditions(condition)))

    assert result.rule_ids == ("R-COND-01",)
    assert result.exclusions.excluded_tags == {
        IngredientTag.EXFOLIATING_ACID,
        IngredientTag.SALICYLIC_ACID,
        IngredientTag.RETINOID,
        IngredientTag.FRAGRANCE,
    }


def test_any_other_condition_means_no_targeted_actives() -> None:
    result = evaluate(all_no(), health(conditions=conditions(Condition.OTHER)))

    assert result.rule_ids == ("R-COND-02",)
    assert result.exclusions.no_targeted_actives is True


def test_eczema_and_another_condition_apply_both_condition_rules() -> None:
    result = evaluate(all_no(), health(conditions=conditions(Condition.ECZEMA, Condition.OTHER)))

    assert result.rule_ids == ("R-COND-01", "R-COND-02")
    assert result.exclusions.no_targeted_actives is True
    assert IngredientTag.FRAGRANCE in result.exclusions.excluded_tags


def test_combined_caution_rules_add_up() -> None:
    result = evaluate(all_no(), health(pregnant=YES, procedure=YES, isotretinoin_finished=YES))

    assert result.outcome is Outcome.PROCEED_WITH_CAUTION
    assert result.rule_ids == (
        "R-PREG-01",
        "R-PREG-02",
        "R-PREG-03",
        "R-PREG-04",
        "R-ISO-01",
        "R-PROC-01",
    )
    assert result.exclusions.excluded_tags == PREGNANCY_TAGS
    assert result.exclusions.no_targeted_actives is True


def test_every_caution_question_answered_no_passes() -> None:
    result = evaluate(all_no(), HEALTH_NO)

    assert result.outcome is Outcome.PROCEED
    assert result.exclusions == Exclusions()


# 9 ---------------------------------------------------------------------------------------


def test_every_rule_has_a_unique_id_and_a_source() -> None:
    ids = [rule.id for rule in RULES]

    assert len(ids) == len(set(ids))
    assert all(rule.source.strip() for rule in RULES)
    assert all(rule.message.strip() for rule in RULES)
    assert RULES_VERSION


def test_every_rule_the_form_can_fire_exists() -> None:
    assert set(WARNING_SIGN_RULE.values()) <= set(RULES_BY_ID)
    assert set(WARNING_SIGN_RULE) == set(WarningSign)
    assert len(set(WARNING_SIGN_RULE.values())) == len(WarningSign)


def test_the_rule_list_is_the_one_in_the_design() -> None:
    assert [rule.id for rule in RULES] == [
        "R-EMG-01", "R-EMG-02", "R-EMG-03", "R-EMG-04", "R-EMG-05", "R-EMG-06", "R-EMG-07",
        "R-DERM-01", "R-DERM-02", "R-DERM-03", "R-DERM-04", "R-DERM-05", "R-DERM-06", "R-DERM-08",
        "R-DERM-07",  # feature D: a severe reaction to a product (slice 6b)
        "R-PREG-01", "R-PREG-02", "R-PREG-03", "R-PREG-04", "R-ISO-01", "R-ISO-02", "R-RX-01",
        "R-PROC-01", "R-COND-01", "R-COND-02",
    ]  # fmt: skip
