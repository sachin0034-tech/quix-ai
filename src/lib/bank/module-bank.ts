import type { BankQuestion, ModuleQuiz, OptionLabel } from "@/types/quiz";
import { MODULE_SIZE } from "@/lib/blueprint";
import data from "./module-bank.json";
import level2Data from "./level-2.json";

/**
 * The By Module exams of the Developer track: Modules 1-5, Level 1. Generated from 1.md..5.md by
 * scripts/build-module-bank.ts (npm run bank:modules). These questions are module-only: they never enter the
 * exam-weighted full mock, which keeps drawing from the existing Level 1 bank.
 * Levels 2 and 3 have the same five modules; their questions live in the database (see levelFromDatabase below).
 * Level 2 is also built in (level-2/1.md..5.md, npm run bank:level2) and used while the database holds none (levelFromCode).
 */

/** The Skill Jar course behind each module, so every module-quiz explanation links to where to read more */
const COURSE_BASE = "https://anthropic-partners.skilljar.com/path/claude-certified-developer-foundations";
const COURSE_OF_MODULE: Record<number, { name: string; slug: string }> = {
  1: { name: "MSO Foundations", slug: "mso-foundations" },
  2: { name: "Production-Grade Prompting, Agents & Tool Use", slug: "production-grade-prompting-agents-tool-use" },
  3: { name: "Claude Code, MCP & Integration", slug: "claude-code-mcp-integration" },
  4: { name: "Production Engineering, Evals & Security", slug: "production-engineering-evals-security" },
  5: { name: "Accelerators & IP Contribution", slug: "accelerators-ip-contribution" },
};
const courseLink = (module: number) => {
  const c = COURSE_OF_MODULE[module];
  return c ? [{ title: c.name, url: `${COURSE_BASE}/${c.slug}`, course: c.name }] : [];
};

/** Far above any database id, so the two can never collide */
const ID_BASE = 9_000_000;

interface RawModule {
  module: number;
  title: string;
  level: number;
  questions: { n: number; difficulty: BankQuestion["difficulty"]; question: string; options: { label: string; text: string }[]; answer: string; explanation: string }[];
}

const raw = (data as { modules: RawModule[] }).modules;

export const moduleName = (n: number) => `Module ${n}`;

const toBank = (modules: RawModule[], idBase: number, level?: number): BankQuestion[] =>
  modules.flatMap((m) =>
    m.questions.map<BankQuestion>((q) => ({
      id: idBase + m.module * 1000 + q.n,
      track: "developer",
      domain: `${moduleName(m.module)}: ${m.title}`,
      subSkill: m.title,
      difficulty: q.difficulty,
      question: q.question,
      options: q.options.map((o) => ({ label: o.label as OptionLabel, text: o.text })),
      answer: q.answer,
      explanation: q.explanation,
      guideVersion: "v1.0",
      submoduleName: moduleName(m.module),
      moduleOnly: true,
      resources: courseLink(m.module),
      ...(level ? { level } : {}),
    }))
  );

export const MODULE_BANK: BankQuestion[] = toBank(raw, ID_BASE);

/**
 * Modules whose Level 1 quiz is planned instead of random: the first MODULE_SIZE questions of the module file, asked in
 * file order. For MSO Foundations (Module 1) these are questions 1-15, which run through How LLMs Behave, Models &
 * Reasoning, Prompting Modes and the Technical Substrate in turn; questions 16-23 are alternates and stay out.
 */
const PLANNED_MODULES: readonly number[] = [1];

const quizzes = (modules: RawModule[], bank: BankQuestion[], planned = true): ModuleQuiz[] =>
  modules.map((m) => {
    const extras = bank.filter((q) => q.submoduleName === moduleName(m.module));
    const plan = planned && PLANNED_MODULES.includes(m.module) ? extras.slice(0, MODULE_SIZE).map((q) => q.id) : undefined;
    return { name: moduleName(m.module), description: m.title, position: m.module, lessons: [], extras, plan };
  });

/** One quiz per module; its questions are drawn together (no lessons) */
export const MODULE_QUIZZES: ModuleQuiz[] = quizzes(raw, MODULE_BANK);

/** The course (submodule) names a Level 2 or 3 question can carry in the database, and the module each one is */
const MODULE_OF_COURSE: Record<string, number> = {
  "MSO Foundations": 1,
  "Production-Grade Prompting, Agents & Tool Use": 2,
  "Claude Code, MCP & Integration": 3,
  "Production Engineering, Evals & Security": 4,
  "Accelerators & IP Contribution": 5,
  "Accelerators, IP & Deployment": 5,
};

/** What a Developer level holds: the questions of its By Module quizzes, those quizzes, and the pool of its full mock */
export interface LevelSet {
  /** The module question set of the level: the only questions the By Module quizzes draw from */
  bank: BankQuestion[];
  quizzes: ModuleQuiz[];
  /** Full mock pool of the level: the module question set plus the level's other questions in the bank */
  mock: BankQuestion[];
}

/**
 * A database level (1, 2 or 3) as the database holds it, regrouped into Modules 1-5 by course.
 * By Module quizzes use only the module question set (moduleQuiz); the full mock also takes the level's other questions.
 * Questions keep their own lesson link (resources), which is what shows under an explanation.
 * Returns null when the database holds no module question set for the level.
 */
export function levelFromDatabase(bank: BankQuestion[], level: number): LevelSet | null {
  const titles = new Map(raw.map((m) => [m.module, m.title]));
  const regroup = (q: BankQuestion): BankQuestion => {
    const n = MODULE_OF_COURSE[q.submoduleName as string];
    return { ...q, domain: `${moduleName(n)}: ${titles.get(n)}`, submoduleName: moduleName(n), moduleOnly: true, resources: q.resources?.length ? q.resources : courseLink(n) };
  };
  const inLevel = bank.filter((q) => q.track === "developer" && (q.level ?? 1) === level && q.submoduleName != null && MODULE_OF_COURSE[q.submoduleName] != null);
  const set = inLevel.filter((q) => q.moduleQuiz).map(regroup);
  if (!set.length) return null;
  const others = inLevel.filter((q) => !q.moduleQuiz).map(regroup);
  // Random draw: the planned quiz order of the built-in Module 1 file does not apply to the database set
  return { bank: set, quizzes: quizzes(raw, set, false), mock: [...set, ...others] };
}

/** Far above the Level 1 ids (and any database id), so the built-in Level 2 questions can never collide with them */
const LEVEL2_ID_BASE = 9_200_000;
const level2Raw = (level2Data as { modules: RawModule[] }).modules;

/**
 * Level 2 as built into the code: the five module files in level-2/, stored with level 2 and module-only like the
 * database's questions. The caller uses it only while the database holds no Level 2 questions.
 */
export function levelFromCode(): LevelSet {
  const bank = toBank(level2Raw, LEVEL2_ID_BASE, 2);
  return { bank, quizzes: quizzes(level2Raw, bank), mock: bank };
}
