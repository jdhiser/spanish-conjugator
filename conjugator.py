#!/usr/bin/env python3
from __future__ import annotations

import argparse
import random
import sys
import unicodedata
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple


class PersonSlot(str, Enum):
	YO = "yo"
	TU = "tú"
	EL_ELLA_USTED = "él/ella/usted"
	NOSOTROS = "nosotros/as"
	VOSOTROS = "vosotros/as"
	ELLOS_USTEDES = "ellos/ellas/ustedes"


PERSON_ORDER: List[PersonSlot] = [
	PersonSlot.YO,
	PersonSlot.TU,
	PersonSlot.EL_ELLA_USTED,
	PersonSlot.NOSOTROS,
	PersonSlot.VOSOTROS,
	PersonSlot.ELLOS_USTEDES,
]


class Tense(str, Enum):
	PRESENT = "presente (indicativo)"
	PRETERITE = "pretérito (indicativo)"
	IMPERFECT = "imperfecto (indicativo)"
	FUTURE = "futuro (indicativo)"
	CONDITIONAL = "condicional (indicativo)"
	SUBJ_PRESENT = "presente (subjuntivo)"


REGULAR_TENSES: List[Tense] = [
	Tense.PRESENT,
	Tense.PRETERITE,
	Tense.IMPERFECT,
	Tense.FUTURE,
	Tense.CONDITIONAL,
	Tense.SUBJ_PRESENT,
]


TENSE_NAME_MAP: Dict[str, Tense] = {
	"present": Tense.PRESENT,
	"pres": Tense.PRESENT,
	"preterite": Tense.PRETERITE,
	"pret": Tense.PRETERITE,
	"imperfect": Tense.IMPERFECT,
	"imp": Tense.IMPERFECT,
	"future": Tense.FUTURE,
	"fut": Tense.FUTURE,
	"conditional": Tense.CONDITIONAL,
	"cond": Tense.CONDITIONAL,
	"subj_present": Tense.SUBJ_PRESENT,
	"subj": Tense.SUBJ_PRESENT,
}


def parse_tenses(spec: str) -> List[Tense]:
	"""
	parse_tenses

	Parameters:
		spec:
			Comma-separated list of tense names, or "all".

	Return:
		List of selected Tense values.

	Raises:
		ValueError on unknown tense names.
	"""
	
	spec = spec.strip().lower()
	if spec in ("all", "*"):
		return list(REGULAR_TENSES)

	parts = [p.strip() for p in spec.split(",") if p.strip()]
	if not parts:
		return list(REGULAR_TENSES)

	out: List[Tense] = []
	seen: set[Tense] = set()
	for p in parts:
		if p not in TENSE_NAME_MAP:
			raise ValueError(
				f"Unknown tense '{p}'. Valid: all, "
				+ ", ".join(sorted(set(TENSE_NAME_MAP.keys())))
			)
		tn = TENSE_NAME_MAP[p]
		if tn in seen:
			continue
		seen.add(tn)
		out.append(tn)

	return out


@dataclass(frozen=True)
class Subject:
	text_es: str
	slot: PersonSlot
	text_en: str


@dataclass(frozen=True)
class Verb:
	infinitive: str
	english: str


@dataclass
class Question:
	subject: Subject
	verb: Verb
	tense: Tense
	expected: str
	all_forms_by_tense: Dict[Tense, Dict[PersonSlot, str]]
	max_answers: int
	is_review: bool = False
	wrong_count: int = 0


@dataclass
class ScheduledReview:
	question: Question
	due_turn: int


def strip_accents(s: str) -> str:
	"""
	strip_accents

	Parameters:
		s:
			Input string.

	Return:
		String with accents removed.
	"""
	
	nfkd = unicodedata.normalize("NFKD", s)
	return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def classify_regular_verb(infinitive: str) -> str:
	"""
	classify_regular_verb

	Parameters:
		infinitive:
			Spanish infinitive ending in -ar, -er, or -ir.

	Return:
		One of: "ar", "er", "ir".

	Raises:
		ValueError if the verb is not a supported regular infinitive.
	"""
	
	if infinitive.endswith("ar"):
		return "ar"
	if infinitive.endswith("er"):
		return "er"
	if infinitive.endswith("ir"):
		return "ir"
	raise ValueError(f"Unsupported infinitive (expected -ar/-er/-ir): {infinitive}")


def stem(infinitive: str) -> str:
	"""
	stem

	Parameters:
		infinitive:
			Spanish infinitive.

	Return:
		Stem (infinitive without the final -ar/-er/-ir).
	"""
	
	return infinitive[:-2]


def conjugation_table_regular(infinitive: str, tense: Tense) -> Dict[PersonSlot, str]:
	"""
	conjugation_table_regular

	Parameters:
		infinitive:
			Regular Spanish infinitive ending in -ar, -er, or -ir.
		tense:
			Target tense/mood to conjugate.

	Return:
		Mapping of PersonSlot -> conjugated form.
	"""
	
	vclass = classify_regular_verb(infinitive)
	st = stem(infinitive)

	if tense == Tense.PRESENT:
		if vclass == "ar":
			endings = ["o", "as", "a", "amos", "áis", "an"]
		elif vclass == "er":
			endings = ["o", "es", "e", "emos", "éis", "en"]
		else:
			endings = ["o", "es", "e", "imos", "ís", "en"]
		return {slot: st + end for slot, end in zip(PERSON_ORDER, endings)}

	if tense == Tense.PRETERITE:
		if vclass == "ar":
			endings = ["é", "aste", "ó", "amos", "asteis", "aron"]
		else:
			endings = ["í", "iste", "ió", "imos", "isteis", "ieron"]
		return {slot: st + end for slot, end in zip(PERSON_ORDER, endings)}

	if tense == Tense.IMPERFECT:
		if vclass == "ar":
			endings = ["aba", "abas", "aba", "ábamos", "abais", "aban"]
		else:
			endings = ["ía", "ías", "ía", "íamos", "íais", "ían"]
		return {slot: st + end for slot, end in zip(PERSON_ORDER, endings)}

	if tense == Tense.FUTURE:
		endings = ["é", "ás", "á", "emos", "éis", "án"]
		return {slot: infinitive + end for slot, end in zip(PERSON_ORDER, endings)}

	if tense == Tense.CONDITIONAL:
		endings = ["ía", "ías", "ía", "íamos", "íais", "ían"]
		return {slot: infinitive + end for slot, end in zip(PERSON_ORDER, endings)}

	if tense == Tense.SUBJ_PRESENT:
		if vclass == "ar":
			endings = ["e", "es", "e", "emos", "éis", "en"]
		else:
			endings = ["a", "as", "a", "amos", "áis", "an"]
		return {slot: st + end for slot, end in zip(PERSON_ORDER, endings)}

	raise ValueError(f"Unsupported tense: {tense}")


def english_hint(subject: Subject, verb: Verb, tense: Tense) -> str:
	"""
	english_hint

	Parameters:
		subject:
			Subject (Spanish + English).
		verb:
			Verb (Spanish infinitive + English gloss).
		tense:
			Target tense.

	Return:
		English hint string, written as natural English.
	"""
	
	base = verb.english
	if tense == Tense.PRESENT:
		return f"{subject.text_en} {base}"
	if tense == Tense.PRETERITE:
		return f"{subject.text_en} {base}ed (I did it once / completed)"
	if tense == Tense.IMPERFECT:
		return f"{subject.text_en} used to {base} / was {base}ing"
	if tense == Tense.FUTURE:
		return f"{subject.text_en} will {base}"
	if tense == Tense.CONDITIONAL:
		return f"{subject.text_en} would {base}"
	if tense == Tense.SUBJ_PRESENT:
		return f"... that {subject.text_en} {base} (subjunctive)"
	return f"{subject.text_en} {base}"


def build_all_tenses(infinitive: str, tenses: Sequence[Tense]) -> Dict[Tense, Dict[PersonSlot, str]]:
	"""
	build_all_tenses

	Parameters:
		infinitive:
			Regular infinitive.

	Return:
		Mapping: tense -> (person slot -> conjugation).
	"""
	
	out: Dict[Tense, Dict[PersonSlot, str]] = {}
	for tn in tenses:
		out[tn] = conjugation_table_regular(infinitive, tn)
	return out


def make_answer_choices(
	all_forms_by_tense: Dict[Tense, Dict[PersonSlot, str]],
	target_tense: Tense,
	target_slot: PersonSlot,
	max_answers: int,
) -> List[Tuple[int, Tense, PersonSlot, str]]:
	"""
	make_answer_choices

	Parameters:
		all_forms_by_tense:
			All conjugations for all supported tenses.
		target_tense:
			The tense the user is being quizzed on.
		target_slot:
			The person slot the user is being quizzed on.
		max_answers:
			Maximum number of answer choices to present.

	Return:
		Randomized list of (choice_number, tense, slot, conjugated_form).
	"""
	
	items: List[Tuple[Tense, PersonSlot, str]] = []
	for tn, table in all_forms_by_tense.items():
		for slot, form in table.items():
			items.append((tn, slot, form))

	# Always include the correct answer
	correct = (target_tense, target_slot, all_forms_by_tense[target_tense][target_slot])
	items = [i for i in items if i != correct]
	random.shuffle(items)

	chosen = [correct] + items[: max(0, max_answers - 1)]
	random.shuffle(chosen)

	out: List[Tuple[int, Tense, PersonSlot, str]] = []
	for idx, (tn, slot, form) in enumerate(chosen, start=1):
		out.append((idx, tn, slot, form))
	return out


def read_answer(max_choice: int) -> str:
	"""
	read_answer

	Parameters:
		max_choice:
			Maximum valid numeric choice.

	Return:
		Raw user input stripped of surrounding whitespace.
	"""
	
	return input(f"Your answer (type the form, or 1-{max_choice}): ").strip()


def check_answer(
	user: str,
	expected: str,
	choices: List[Tuple[int, Tense, PersonSlot, str]],
) -> Tuple[bool, Optional[str]]:
	"""
	check_answer

	Parameters:
		user:
			User-provided answer (either a number or a conjugated form).
		expected:
			Expected conjugated form.
		choices:
			Choice list.

	Return:
		(is_correct, feedback_message_if_incorrect_or_accent_hint)
	"""
	
	if user.isdigit():
		n = int(user)
		for idx, _tn, _slot, form in choices:
			if idx == n:
				user = form
				break

	if user == expected:
		return (True, None)

	if strip_accents(user) == strip_accents(expected):
		return (False, "Close: spelling is right but you're missing/incorrect on accents.")

	return (False, None)


def ask_question(q: Question) -> bool:
	"""
	ask_question

	Parameters:
		q:
			Question payload.

	Return:
		True if correct, False if incorrect.
	"""
	
	print()
	if q.is_review:
		print("REVIEW (you missed this before)")

	print(f"Subject: {q.subject.text_es}")
	print(f"Verb: {q.verb.infinitive}")
	print(f"Tense: {q.tense.value}")
	print(f"English hint: {english_hint(q.subject, q.verb, q.tense)}")
	print()

	choices = make_answer_choices(
		q.all_forms_by_tense,
		q.tense,
		q.subject.slot,
		q.max_answers,
	)
	print("Answer choices (all tenses, randomized):")
	for idx, _tn, _slot, form in choices:
		# Per user request: do not reveal person/tense labels here.
		print(f"  {idx}. {form}")
	print()

	user = read_answer(len(choices))
	ok, feedback = check_answer(user, q.expected, choices)
	if ok:
		print("✅ Correct.")
		return True

	print("❌ Not correct.")
	if feedback is not None:
		print(feedback)
	print(f"Expected: {q.expected}")
	return False


def make_random_question(
	subjects: Sequence[Subject],
	verbs: Sequence[Verb],
	tenses: Sequence[Tense],
	max_answers: int,
) -> Question:
	"""
	make_random_question

	Parameters:
		subjects:
			Subject pool.
		verbs:
			Verb pool.
		tenses:
			Tense pool.

	Return:
		Newly generated Question.
	"""
	
	subj = random.choice(list(subjects))
	vb = random.choice(list(verbs))
	tn = random.choice(list(tenses))

	all_forms_by_tense = build_all_tenses(vb.infinitive, tenses)
	expected = all_forms_by_tense[tn][subj.slot]

	return Question(
		subject=subj,
		verb=vb,
		tense=tn,
		expected=expected,
		all_forms_by_tense=all_forms_by_tense,
		max_answers=max_answers,
		is_review=False,
		wrong_count=0,
	)



def main() -> int:
	"""
	main

	Parameters:
		None

	Return:
		Process exit code.
	"""
	
	parser = argparse.ArgumentParser(
		prog="conjugator.py",
		description="Spanish verb drill for regular verbs.",
	)
	parser.add_argument(
		"--max-answers",
		type=int,
		default=5,
		help="Maximum number of answer choices per question (default: 5).",
	)
	parser.add_argument(
		"--tenses",
		type=str,
		default="all",
		help=(
			"Comma-separated tenses to test, or 'all'. "
			"Examples: present,preterite ; imp,fut ; subj. "
			"Valid names: " + ", ".join(sorted(set(TENSE_NAME_MAP.keys())))
		),
	)

	args = parser.parse_args()

	if args.max_answers < 2:
		print("--max-answers must be >= 2", file=sys.stderr)
		return 2

	try:
		quiz_tenses = parse_tenses(args.tenses)
	except ValueError as e:
		print(str(e), file=sys.stderr)
		return 2

	max_answers: int = int(args.max_answers)

	random.seed()

	subjects: List[Subject] = [
		Subject("yo", PersonSlot.YO, "I"),
		Subject("tú", PersonSlot.TU, "you"),
		Subject("usted", PersonSlot.EL_ELLA_USTED, "you"),
		Subject("él", PersonSlot.EL_ELLA_USTED, "he"),
		Subject("ella", PersonSlot.EL_ELLA_USTED, "she"),
		Subject("nosotros", PersonSlot.NOSOTROS, "we"),
		Subject("vosotros", PersonSlot.VOSOTROS, "you all"),
		Subject("ustedes", PersonSlot.ELLOS_USTEDES, "you all"),
		Subject("ellos", PersonSlot.ELLOS_USTEDES, "they"),
		Subject("ellas", PersonSlot.ELLOS_USTEDES, "they"),
		Subject("mi madre", PersonSlot.EL_ELLA_USTED, "my mother"),
		Subject("mi amigo", PersonSlot.EL_ELLA_USTED, "my friend"),
		Subject("la gente", PersonSlot.EL_ELLA_USTED, "people"),
		Subject("mis amigos", PersonSlot.ELLOS_USTEDES, "my friends"),
		Subject("mis padres", PersonSlot.ELLOS_USTEDES, "my parents"),
		Subject("los estudiantes", PersonSlot.ELLOS_USTEDES, "the students"),
	]

	verbs: List[Verb] = [
		Verb("hablar", "speak"),
		Verb("trabajar", "work"),
		Verb("estudiar", "study"),
		Verb("mirar", "watch"),
		Verb("comprar", "buy"),
		Verb("comer", "eat"),
		Verb("beber", "drink"),
		Verb("aprender", "learn"),
		Verb("vender", "sell"),
		Verb("vivir", "live"),
		Verb("abrir", "open"),
		Verb("escribir", "write"),
		Verb("recibir", "receive"),
	]

	scheduled: List[ScheduledReview] = []
	turn = 0

	print("Spanish verb drill (regular verbs). Ctrl-C to exit.")
	print("Tip: you can answer with the conjugated form OR the choice number.")

	try:
		while True:
			turn += 1

			due_reviews = [sr for sr in scheduled if sr.due_turn <= turn]
			ask_review = False
			if due_reviews:
				ask_review = True
			elif scheduled and random.random() < 0.15:
				ask_review = True

			if ask_review and scheduled:
				scheduled.sort(key=lambda sr: sr.due_turn)
				sr = scheduled.pop(0)
				q = sr.question
				q.is_review = True
			else:
				q = make_random_question(subjects, verbs, quiz_tenses, max_answers)

			ok = ask_question(q)
			if ok:
				continue

			q.wrong_count += 1
			review_turn = turn + 3
			scheduled.append(ScheduledReview(question=q, due_turn=review_turn))
			print(f"(Will ask again in ~3+ questions; scheduled for turn >= {review_turn})")

	except KeyboardInterrupt:
		print("\nExiting. Bye.")
		return 0


if __name__ == "__main__":
	raise SystemExit(main())

