import { describe, expect, it } from "vitest";
import { levelFromDatabase } from "@/lib/bank/module-bank";
import type { BankQuestion } from "@/types/quiz";

const q = (id: number, over: Partial<BankQuestion>): BankQuestion => ({
  id, track: "developer", domain: "Tools and MCPs", subSkill: "Tool Implementation", difficulty: "Medium", question: `Q${id}`,
  options: [{ label: "A", text: "a" }, { label: "B", text: "b" }, { label: "C", text: "c" }, { label: "D", text: "d" }],
  answer: "A", guideVersion: "v1.0", submoduleName: "MSO Foundations", level: 1, ...over,
});
const link = { title: "How LLMs Behave (MSO Foundations)", url: "https://example.com/lesson", course: "MSO Foundations", lesson: "How LLMs Behave" };

describe("levelFromDatabase", () => {
  const bank = [
    q(1, { moduleQuiz: true, moduleOnly: true, level: 1, resources: [link] }),
    q(2, { moduleQuiz: true, moduleOnly: true, level: 2 }),
    q(3, { level: 1 }), // an older question: full mock only
    q(4, { level: 3, moduleOnly: true }), // an older Level 3 question: full mock only
    q(5, { moduleQuiz: true, moduleOnly: true, level: 3, submoduleName: "Claude Code, MCP & Integration" }),
  ];

  it("builds a level's module quizzes from its module question set only", () => {
    const one = levelFromDatabase(bank, 1);
    expect(one?.bank.map((x) => x.id)).toEqual([1]);
    expect(one?.quizzes.find((m) => m.name === "Module 1")?.extras.map((x) => x.id)).toEqual([1]);
    expect(levelFromDatabase(bank, 3)?.bank.map((x) => x.id)).toEqual([5]);
  });

  it("puts the level's other questions in the full mock pool only", () => {
    expect(levelFromDatabase(bank, 1)?.mock.map((x) => x.id).sort()).toEqual([1, 3]);
    expect(levelFromDatabase(bank, 3)?.mock.map((x) => x.id).sort()).toEqual([4, 5]);
  });

  it("keeps each question's lesson link and groups it under Module N", () => {
    const first = levelFromDatabase(bank, 1)?.bank[0];
    expect(first?.resources).toEqual([link]);
    expect(first?.submoduleName).toBe("Module 1");
    expect(levelFromDatabase(bank, 3)?.bank[0].submoduleName).toBe("Module 3");
  });

  it("returns null when the database has no module question set for the level", () => {
    expect(levelFromDatabase([q(3, { level: 1 })], 1)).toBeNull();
  });
});
