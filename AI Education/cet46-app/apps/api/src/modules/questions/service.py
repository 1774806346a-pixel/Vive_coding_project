from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.enums import ExamType as DBExamType
from models.enums import QuestionDifficulty as DBQuestionDifficulty
from models.enums import QuestionType as DBQuestionType
from models.question import Question
from src.schemas.common import Difficulty, ExamType, QuestionType
from src.schemas.questions import QuestionItem, QuestionsListResponse


MCQ_SEEDS = [
    {
        "passage": (
            "Many students assume that learning progress depends only on talent. However, research shows that "
            "disciplined review and repeated retrieval practice often matter more than raw aptitude. In exam "
            "settings, students who revisit weak points systematically usually outperform those who only read notes once."
        ),
        "stem": "What is the main point of the passage?",
        "answer_key": "C",
        "reference_answer": "The passage argues that disciplined review matters more than raw talent in learning progress.",
        "options": [
            "Talent is the only factor in exam success.",
            "Reading notes once is enough for most students.",
            "Systematic review and retrieval practice drive better results.",
            "Exam performance is unrelated to study habits.",
        ],
        "key_points": ["discipline and review", "retrieval practice", "better exam results"],
        "difficulty": DBQuestionDifficulty.MEDIUM,
    },
    {
        "passage": (
            "When educators pilot new grading rubrics, they convene calibration meetings so every instructor can score essays "
            "with the same standards. The pilot data showed that variance between graders steadily declined with each meeting."
        ),
        "stem": "What evidence does the passage cite in support of calibration meetings?",
        "answer_key": "B",
        "reference_answer": "Calibration meetings cut grading variance and align instructors on shared criteria.",
        "options": [
            "Students preferred the new rubric.",
            "Meeting data showed less scoring variance and aligned criteria.",
            "The rubric saved faculty time grading.",
            "Calibration meetings replaced the rubrics entirely.",
        ],
        "key_points": ["lower variance between graders", "shared scoring criteria"],
        "difficulty": DBQuestionDifficulty.MEDIUM,
    },
    {
        "passage": (
            "Students who review a passage actively often write down the author’s claim, supporting evidence, and opposing "
            "viewpoints. This process helps them detect weak understanding before the exam rather than during it."
        ),
        "stem": "Why does active review help before an exam?",
        "answer_key": "A",
        "reference_answer": "Active review reveals weak understanding before the test begins.",
        "options": [
            "It exposes weak understanding before the exam.",
            "It guarantees a perfect score.",
            "It removes the need to read the passage twice.",
            "It makes note-taking unnecessary.",
        ],
        "key_points": ["detect weak understanding early", "before the exam"],
        "difficulty": DBQuestionDifficulty.EASY,
    },
    {
        "passage": (
            "Some learners confuse familiarity with mastery. Seeing the same page repeatedly may feel productive, but retrieval "
            "practice forces the brain to reconstruct meaning, which provides stronger evidence of real understanding."
        ),
        "stem": "Which contrast is highlighted in the passage?",
        "answer_key": "D",
        "reference_answer": "The passage contrasts familiarity from rereading with real mastery from retrieval practice.",
        "options": [
            "Vocabulary practice versus grammar review.",
            "Teacher feedback versus peer feedback.",
            "Skimming passages versus translating them.",
            "Passive familiarity versus active mastery.",
        ],
        "key_points": ["familiarity vs mastery", "retrieval practice"],
        "difficulty": DBQuestionDifficulty.MEDIUM,
    },
    {
        "passage": (
            "In timed reading tests, strong performers do not only read faster. They also decide quickly which details are central "
            "to the question and which are decorative examples that can be ignored."
        ),
        "stem": "What skill besides speed helps strong performers?",
        "answer_key": "C",
        "reference_answer": "They can distinguish central details from decorative examples.",
        "options": [
            "Memorizing every sentence.",
            "Guessing without evidence.",
            "Separating key information from decorative details.",
            "Ignoring the question stem completely.",
        ],
        "key_points": ["identify key information", "ignore decorative examples"],
        "difficulty": DBQuestionDifficulty.MEDIUM,
    },
]


SHORT_ANSWER_SEEDS = [
    {
        "passage": (
            "A university reading club tested two preparation methods before CET-6. Group A repeatedly highlighted passages "
            "but rarely checked what they forgot. Group B used timed recall: after reading, students wrote down the argument, "
            "key evidence, and weak points from memory, then compared with the original text. After six weeks, Group B showed "
            "stronger comprehension and more stable test scores."
        ),
        "stem": "Why did Group B achieve better results? Answer in one or two sentences.",
        "reference_answer": (
            "Group B actively recalled the passage structure, evidence, and weak points from memory, which strengthened "
            "comprehension and made their exam performance more stable."
        ),
        "key_points": [
            "active recall / retrieval",
            "remembering argument and evidence",
            "improved comprehension or stable scores",
        ],
        "difficulty": DBQuestionDifficulty.HARD,
    },
    {
        "passage": (
            "Researchers compared two writing routines. Group C outlined their arguments, key evidence, and planned revisions "
            "before drafting. Group D jumped into writing without that preparation. Group C produced more coherent drafts and needed fewer edits."
        ),
        "stem": "Explain why the planning routine produced stronger drafts.",
        "reference_answer": (
            "The planning routine surfaced structure, evidence, and revision plans up front, which made drafts more coherent and reduced later edits."
        ),
        "key_points": [
            "structured planning / outlining",
            "anticipating revisions / editing roadmap",
            "more coherent drafts / fewer edits",
        ],
        "difficulty": DBQuestionDifficulty.MEDIUM,
    },
    {
        "passage": (
            "A teacher asked students to summarize each paragraph in a reading passage before answering comprehension questions. "
            "Those summaries helped them keep track of how the author’s argument developed from introduction to conclusion."
        ),
        "stem": "Why did paragraph summaries help the students?",
        "reference_answer": (
            "The summaries helped students track the structure of the author’s argument and see how the main idea developed."
        ),
        "key_points": [
            "track argument structure",
            "follow development from introduction to conclusion",
        ],
        "difficulty": DBQuestionDifficulty.EASY,
    },
    {
        "passage": (
            "During exam practice, one group checked only whether their answers matched the key. Another group also explained why "
            "the wrong options failed. Over time, the second group became better at avoiding the same distractors."
        ),
        "stem": "Why did the second group improve more over time?",
        "reference_answer": (
            "Because they analyzed why wrong options were wrong, they learned to avoid similar distractors in later questions."
        ),
        "key_points": [
            "analyzed wrong options",
            "learned to avoid similar distractors",
            "improved over time",
        ],
        "difficulty": DBQuestionDifficulty.MEDIUM,
    },
    {
        "passage": (
            "A study found that students often lose points on short-answer questions not because they misunderstand the passage, "
            "but because they mention one relevant detail and ignore the main conclusion the question asks for."
        ),
        "stem": "What common short-answer mistake does the passage describe?",
        "reference_answer": (
            "Students mention one relevant detail but fail to state the main conclusion required by the question."
        ),
        "key_points": [
            "mention only one detail",
            "miss the main conclusion",
            "answer does not match question focus",
        ],
        "difficulty": DBQuestionDifficulty.MEDIUM,
    },
]


WRITING_SEEDS = {
    DBExamType.CET4: [
        {
            "stem": "Should college students learn practical skills before graduation?",
            "passage": (
                "Directions: For this part, you are allowed 30 minutes to write a short essay on whether "
                "college students should learn practical skills before graduation. You should write at least "
                "120 words but no more than 180 words."
            ),
            "reference_answer": (
                "A strong response should take a clear position, explain why practical skills matter or do not "
                "matter, and support the view with concrete examples connected to college life or future work."
            ),
            "key_points": [
                "clear position",
                "reasons or arguments",
                "specific examples",
                "link to study or career",
            ],
            "difficulty": DBQuestionDifficulty.MEDIUM,
        },
        {
            "stem": "How can students make better use of their spare time on campus?",
            "passage": (
                "Directions: For this part, you are allowed 30 minutes to write a short essay on how students "
                "can make better use of their spare time on campus. You should write at least 120 words but "
                "no more than 180 words."
            ),
            "reference_answer": (
                "A strong response should explain common problems in time use, give two or three practical "
                "ways to use spare time well, and end with a concise conclusion."
            ),
            "key_points": [
                "identify spare-time problem",
                "practical suggestions",
                "student perspective",
                "clear conclusion",
            ],
            "difficulty": DBQuestionDifficulty.MEDIUM,
        },
        {
            "stem": "To what extent should universities require internships before graduation?",
            "passage": (
                "Directions: For this part, you are allowed 35 minutes to write an essay discussing "
                "whether universities should require internships before graduation. You should write at "
                "least 150 words but no more than 210 words."
            ),
            "reference_answer": (
                "A strong response should weigh the benefits of internships such as real-world experience "
                "and networking against potential drawbacks like academic pressure, and mention concrete "
                "examples from student life or employers."
            ),
            "key_points": [
                "benefits vs drawbacks",
                "real-world experience",
                "networking or employer perspective",
                "time management challenges",
            ],
            "difficulty": DBQuestionDifficulty.HARD,
        },
    ],
    DBExamType.CET6: [
        {
            "stem": "Does technology make language learning more effective or more distracting?",
            "passage": (
                "Directions: For this part, you are allowed 30 minutes to write an essay on whether technology "
                "makes language learning more effective or more distracting. You should write at least 150 "
                "words but no more than 200 words."
            ),
            "reference_answer": (
                "A strong response should present a balanced but clear argument, discuss both efficiency and "
                "distraction, and support the main claim with specific learning scenarios."
            ),
            "key_points": [
                "clear thesis",
                "discuss effectiveness and distraction",
                "specific learning scenarios",
                "balanced conclusion",
            ],
            "difficulty": DBQuestionDifficulty.MEDIUM,
        },
        {
            "stem": "Why is self-discipline essential in long-term learning?",
            "passage": (
                "Directions: For this part, you are allowed 30 minutes to write an essay on why self-discipline "
                "is essential in long-term learning. You should write at least 150 words but no more than "
                "200 words."
            ),
            "reference_answer": (
                "A strong response should define self-discipline in learning, explain how it affects persistence "
                "and results, and provide concrete examples from exam preparation or daily study."
            ),
            "key_points": [
                "define self-discipline",
                "impact on persistence",
                "impact on learning results",
                "exam or study examples",
            ],
            "difficulty": DBQuestionDifficulty.MEDIUM,
        },
        {
            "stem": "Is online collaboration more effective than face-to-face teamwork in academic projects?",
            "passage": (
                "Directions: For this part, you are allowed 35 minutes to write an essay comparing online "
                "collaboration with face-to-face teamwork in academic projects. You should write at least "
                "180 words but no more than 220 words."
            ),
            "reference_answer": (
                "A strong response should compare both modes, discuss communication challenges, highlight tools "
                "or practices that keep remote teams aligned, and anchor the argument with a specific project example."
            ),
            "key_points": [
                "compare online and offline teamwork",
                "communication challenges",
                "tools or routines for alignment",
                "specific project example",
            ],
            "difficulty": DBQuestionDifficulty.HARD,
        },
    ],
}


class QuestionsService:
    def query_questions(
        self,
        db: Session,
        *,
        exam_type: ExamType,
        question_type: QuestionType,
        difficulty: Difficulty,
        page: int,
        page_size: int,
    ) -> QuestionsListResponse:
        self._ensure_seed_data(db)
        filtered = list(
            db.scalars(
                select(Question).where(
                    Question.exam_type == DBExamType(exam_type.value),
                    Question.question_type == DBQuestionType(question_type.value),
                    Question.difficulty == DBQuestionDifficulty(difficulty.value),
                    Question.status == "active",
                )
            )
        )
        total = len(filtered)
        start = (page - 1) * page_size
        end = start + page_size
        items = [
            QuestionItem(
                question_id=str(q.id),
                exam_type=ExamType(q.exam_type.value),
                question_type=QuestionType(q.question_type.value),
                question_subtype=q.question_subtype or "reading_mcq",
                difficulty=Difficulty(q.difficulty.value),
                passage=q.passage,
                stem=q.stem,
                options=(q.key_points_json or {}).get("options", []),
                key_points=(q.key_points_json or {}).get("key_points", []),
            )
            for q in filtered[start:end]
        ]
        return QuestionsListResponse(items=items, page=page, page_size=page_size, total=total)

    def get_question(self, db: Session, question_id: str) -> Question | None:
        try:
            resolved = int(question_id)
        except (TypeError, ValueError):
            return None
        return db.get(Question, resolved)

    def get_answer_key(self, db: Session, question_id: str) -> str | None:
        question = self.get_question(db, question_id)
        return question.answer_key if question else None

    @staticmethod
    def _ensure_seed_data(db: Session) -> None:
        existing = db.scalar(select(func.count(Question.id))) or 0
        writing_count = db.scalar(
            select(func.count(Question.id)).where(Question.question_type == DBQuestionType.WRITING)
        ) or 0
        if existing >= 48 and writing_count >= 4:
            return

        db.query(Question).delete()
        db.commit()

        records: list[Question] = []
        next_id = 1

        for cycle in range(4):
            for seed in MCQ_SEEDS:
                records.append(
                    Question(
                        id=next_id,
                        tenant_id=0,
                        exam_type=DBExamType.CET6,
                        question_type=DBQuestionType.READING,
                        question_subtype="reading_mcq",
                        passage=seed["passage"],
                        difficulty=seed["difficulty"],
                        stem=f"{seed['stem']} (Set {cycle + 1})",
                        answer_key=seed["answer_key"],
                        reference_answer=seed["reference_answer"],
                        key_points_json={
                            "options": seed["options"],
                            "key_points": seed["key_points"],
                        },
                        source_name=f"seed_mcq_batch_{cycle + 1}",
                        license_status="self_authored",
                        status="active",
                    )
                )
                next_id += 1

        for cycle in range(4):
            for seed in SHORT_ANSWER_SEEDS:
                records.append(
                    Question(
                        id=next_id,
                        tenant_id=0,
                        exam_type=DBExamType.CET6,
                        question_type=DBQuestionType.READING,
                        question_subtype="reading_short_answer",
                        passage=seed["passage"],
                        difficulty=seed["difficulty"],
                        stem=f"{seed['stem']} (Set {cycle + 1})",
                        answer_key="KEY_POINTS",
                        reference_answer=seed["reference_answer"],
                        key_points_json={"key_points": seed["key_points"]},
                        source_name=f"seed_short_answer_batch_{cycle + 1}",
                        license_status="self_authored",
                        status="active",
                    )
                )
                next_id += 1

        for exam_type, seeds in WRITING_SEEDS.items():
            for seed in seeds:
                records.append(
                    Question(
                        id=next_id,
                        tenant_id=0,
                        exam_type=exam_type,
                        question_type=DBQuestionType.WRITING,
                        question_subtype="writing_essay",
                        passage=seed["passage"],
                        difficulty=seed["difficulty"],
                        stem=seed["stem"],
                        answer_key="RUBRIC",
                        reference_answer=seed["reference_answer"],
                        key_points_json={"key_points": seed["key_points"]},
                        source_name=f"seed_{exam_type.value}_writing",
                        license_status="self_authored",
                        status="active",
                    )
                )
                next_id += 1

        db.add_all(records)
        db.commit()


questions_service = QuestionsService()
