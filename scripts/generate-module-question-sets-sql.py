#!/usr/bin/env python3
"""Builds supabase/migrations/0018_module_question_sets.sql from the five module workbooks.

Usage: python3 -I scripts/generate-module-question-sets-sql.py <folder with Module1..5_Practice_Questions.xlsx>
Reads the workbooks only; never changes them. Edit the workbooks and re-run to regenerate the SQL.
"""
import sys, openpyxl

folder = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = "supabase/migrations/0018_module_question_sets.sql"

COURSE = {1: "MSO Foundations", 2: "Production-Grade Prompting, Agents & Tool Use", 3: "Claude Code, MCP & Integration",
          4: "Production Engineering, Evals & Security", 5: "Accelerators & IP Contribution"}
DIFFICULTY = {"Level 1": "Easy", "Level 2": "Medium", "Level 3": "Hard"}
# lesson (as written in the workbook) -> (lesson title in quiz_skilljar_topics, exam domain, sub-skill)
LESSON = {
 (1, "How LLMs Behave"): ("How LLMs Behave", "Model Selection and Optimization", "LLM Fundamentals"),
 (1, "Models & Reasoning"): ("Models & Reasoning", "Model Selection and Optimization", "Model Selection and Tradeoffs"),
 (1, "Prompting Modes"): ("Prompting Modes", "Prompt and Context Engineering", "Prompt Engineering"),
 (1, "Technical Substrate"): ("Technical Substrate", "Applications and Integration", "Claude API Mechanics"),
 (2, "Prompting Craft"): ("Prompting Craft", "Prompt and Context Engineering", "Prompt Engineering"),
 (2, "Extended Thinking"): ("Extended Thinking", "Prompt and Context Engineering", "Prompt Engineering"),
 (2, "Tool-use and Schema Design"): ("Tool-use and Schema Design", "Tools and MCPs", "Tool Implementation"),
 (2, "Streaming Responses"): ("Streaming Responses", "Applications and Integration", "Claude API Mechanics"),
 (2, "Context Engineering"): ("Context Engineering", "Prompt and Context Engineering", "Context Engineering"),
 (2, "Agent Construction"): ("Agent Construction", "Agents and Workflows", "Agent Construction with Claude"),
 (2, "Agent Memory"): ("Agent Memory", "Agents and Workflows", "Agent Architecture"),
 (2, "Multimodal and Batch Ingestion"): ("Multimodal and Batch Ingestion", "Applications and Integration", "Claude API Mechanics"),
 (3, "Permission Modes & Human Gates"): ("Permission Modes & Human Gates", "Claude Code", "Claude Code Operation"),
 (3, "Durable Project Context"): ("Durable Project Context", "Claude Code", "Claude Code Operation"),
 (3, "Packaging Workflows"): ("Packaging Workflows", "Tools and MCPs", "Agentic Customization"),
 (3, "MCP Servers"): ("MCP Servers", "Tools and MCPs", "MCP Server Development"),
 (3, "Enterprise Integration"): ("Enterprise Integration", "Security and Safety", "Identity, Secrets, and Key Management"),
 (4, "Evals & Judges"): ("Evals & Judges", "Eval, Testing, and Debugging", "Debugging and Error Handling"),
 (4, "Testing & Tracing"): ("Testing & Tracing", "Eval, Testing, and Debugging", "Debugging and Error Handling"),
 (4, "Failure Handling"): ("Failure Handling & Model Selection", "Eval, Testing, and Debugging", "Debugging and Error Handling"),
 (4, "Model Selection"): ("Failure Handling & Model Selection", "Model Selection and Optimization", "Model Selection and Tradeoffs"),
 (4, "Cost & Orchestration"): ("Cost & Orchestration", "Model Selection and Optimization", "Cost and Token Management"),
 (4, "Security"): ("Security", "Security and Safety", "AI Application Security"),
 (5, "Packaging for Reuse"): ("Packaging for Reuse", "Applications and Integration", "Software Engineering Foundations"),
 (5, "Contributing Back"): ("Contributing Back", "Applications and Integration", "Software Engineering Foundations"),
 (5, "Requirements & Lifecycle"): ("Requirements & Lifecycle", "Applications and Integration", "Understanding Requirements"),
 (5, "Deployment & Versioning"): ("Deployment & Versioning", "Applications and Integration", "Claude Application Design"),
 (5, "Comparing Platforms"): ("Comparing Platforms", "Applications and Integration", "Claude Application Design"),
 (5, "Trust Boundaries"): ("Trust Boundaries", "Security and Safety", "Guardrails and Safe Deployment"),
}

def q(s):
    s = str(s).strip()
    assert "$q$" not in s, s
    return "$q$" + s + "$q$"

rows, n_per = [], {}
for m in range(1, 6):
    wb = openpyxl.load_workbook(f"{folder}/Module{m}_Practice_Questions.xlsx", read_only=True)
    for sheet in ("Level 1", "Level 2", "Level 3"):
        for r in list(wb[sheet].iter_rows(values_only=True))[1:]:
            if not r[2]: continue
            num, topic, question, a, b, c, d, correct, expl = r[:9]
            lesson = topic.split("›")[0].strip()
            key = (m, lesson)
            if key not in LESSON:
                sys.exit(f"Unmapped lesson {key}")
            ltitle, domain, section = LESSON[key]
            # Systems lifecycle questions belong to their own sub-skill
            if m == 5 and "Systems Lifecycle" in topic: section = "Systems Life Cycle"
            lvl = int(sheet[-1])
            n_per[(m, lvl)] = n_per.get((m, lvl), 0) + 1
            rows.append((m, lvl, n_per[(m, lvl)], domain, section, ltitle, DIFFICULTY[sheet], question, a, b, c, d, str(correct).strip().upper(), expl))
            assert str(correct).strip().upper() in "ABCD" and len(str(correct).strip()) == 1

values = ",\n".join(
    "  (%d, %d, %d, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)" % (m, lvl, n, q(dom), q(sec), q(les), q(dif), q(qu), q(a), q(b), q(c), q(d), q(ans), q(ex))
    for (m, lvl, n, dom, sec, les, dif, qu, a, b, c, d, ans, ex) in rows)
courses = ",\n".join("  (%d, %s)" % (k, q(v)) for k, v in COURSE.items())

sql = f"""-- Module question sets: {len(rows)} questions written for the five Developer modules, Levels 1, 2 and 3.
-- Source: Module1..5_Practice_Questions.xlsx. Generated by scripts/generate-module-question-sets-sql.py; edit the workbooks and
-- regenerate rather than editing this file.
--
-- How the app uses them
--   quiz_questions.module_quiz  true for these questions. The By Module quizzes of every level draw only from them:
--                               15 random questions of the chosen module and level.
--   quiz_questions.module_only  true as well, so the diagnostic, sprints and drills still draw from the existing bank.
--   Full mock                   draws from every question of the track: the existing bank and these.
-- Each question points at its lesson (quiz_questions.topic_id), which is the link shown under its explanation.
-- Safe to re-run: a question already stored with module_quiz = true and the same text is skipped.

-- 1. Structure
alter table quiz_questions add column if not exists level integer not null default 1;
alter table quiz_questions add column if not exists module_quiz boolean not null default false;
create index if not exists quiz_questions_module_quiz_idx on quiz_questions (module_quiz) where module_quiz;

-- 2. The questions
with course(module_no, title) as (values
{courses}
),
home as (
  -- One developer submodule (course) per module: the module card a question is grouped under
  select distinct on (c.module_no) c.module_no, sm.id as submodule_id
  from course c
  join quiz_submodules sm on sm.title = c.title
  join quiz_modules m on m.id = sm.module_id and m.track = 'developer'
  order by c.module_no, sm.id
),
nq(module_no, level, n, domain, section, lesson, difficulty, question, option_a, option_b, option_c, option_d, answer, explanation) as (values
{values}
),
placed as (
  select nq.*, h.submodule_id, d.id as module_id,
         (select t.id from quiz_skilljar_topics t where t.submodule_id = h.submodule_id and t.lesson_title = nq.lesson order by t.id limit 1) as topic_id
  from nq
  join home h on h.module_no = nq.module_no
  join quiz_modules d on d.title = nq.domain and d.track = 'developer'
)
insert into quiz_questions (module_id, section, difficulty, question, option_a, option_b, option_c, option_d, answer, explanation, order_index, module_only, module_quiz, level, submodule_id, topic_id)
select p.module_id, p.section, p.difficulty, p.question, p.option_a, p.option_b, p.option_c, p.option_d, p.answer, p.explanation,
       coalesce((select max(x.order_index) from quiz_questions x where x.module_id = p.module_id), 0)
         + row_number() over (partition by p.module_id order by p.module_no, p.level, p.n),
       true, true, p.level, p.submodule_id, p.topic_id
from placed p
where not exists (select 1 from quiz_questions x where x.module_quiz and x.question = p.question);

-- 3. Check: expect 15 or more questions for every module and level
select sm.title as course, q.level, count(*) as questions
from quiz_questions q
join quiz_submodules sm on sm.id = q.submodule_id
where q.module_quiz
group by sm.title, q.level
order by sm.title, q.level;
"""
open(OUT, "w").write(sql)
import collections
print(len(rows), "questions ->", OUT)
print(collections.Counter((r[0], r[1]) for r in rows))
