import { describe, expect, it } from "vitest";
import { coachTurnSchema } from "@/features/coach/contracts";
import { diagnosisReportSchema } from "@/features/diagnostics/contracts";
import { knowledgeHitSchema } from "@/features/knowledge/contracts";

describe("saved AI output compatibility", () => {
  it("distinguishes local matching scores and preserves legacy semantic citations", () => {
    const hit = {
      id: "source",
      document_id: "note",
      title: "Nota",
      source_url: "/knowledge#document-note",
      source_kind: "authored",
      set_number: null,
      patch: null,
      text: "Orientação de estudo.",
      content_hash: "recorded-hash",
      similarity: null,
      retrieval_method: "lexical",
      lexical_score: 3,
    };
    expect(knowledgeHitSchema.parse(hit).similarity).toBeNull();
    const legacy = {
      ...hit,
      similarity: 0.8,
      retrieval_method: undefined,
      lexical_score: undefined,
    };
    expect(knowledgeHitSchema.parse(legacy).retrieval_method).toBe("semantic");
  });
  const diagnosis = {
    summary: "Revisão da amostra salva.",
    strengths: [],
    weaknesses: [],
    observations: [],
    hypotheses: [],
    recommendations: [
      { title: "Revisar", action: "Compare as observações finais.", evidence_ids: ["sample"] },
    ],
    training_plan: [
      {
        focus: "Revisão",
        exercise: "Compare dois quadros finais.",
        success_criterion: "Registrar uma diferença.",
        duration_minutes: 10,
        evidence_ids: ["sample"],
      },
    ],
    limitations: ["Sem decisões por rodada."],
  };
  it("reads legacy saved diagnostics without exercise or source IDs", () => {
    const parsed = diagnosisReportSchema.shape.diagnosis.parse(diagnosis);
    expect(parsed.training_plan[0].exercise_id).toBeNull();
    expect(parsed.recommendations[0].source_ids).toEqual([]);
  });
  it("reads catalog exercise IDs in new diagnostics", () => {
    const newer = {
      ...diagnosis,
      training_plan: [{ ...diagnosis.training_plan[0], exercise_id: "compare_final_boards" }],
    };
    expect(diagnosisReportSchema.shape.diagnosis.parse(newer).training_plan[0].exercise_id).toBe(
      "compare_final_boards",
    );
  });
  it("reads legacy and new Coach answers", () => {
    const schema = coachTurnSchema.shape.answer.unwrap();
    const answer = {
      answer: "Revise os quadros finais.",
      evidence_status: "grounded",
      evidence_ids: ["tool.1"],
      source_ids: [],
      suggested_exercise: "",
      limitations: ["Sem rodadas."],
    };
    expect(schema.parse(answer).exercise_id).toBeNull();
    expect(schema.parse(answer).match_window).toBeNull();
    const withWindow = schema.parse({
      ...answer,
      match_window: {
        requested_count: 5,
        analyzed_count: 5,
        complete: true,
        metrics: { match_count: 5, average_placement: 4, top_four_rate: 60, win_rate: 20 },
        placements: [1, 5, 2, 8, 4],
        levels: [9, 9, 9, 9, 8],
      },
    });
    expect(withWindow.match_window?.placements).toHaveLength(5);
    expect(schema.parse({ ...answer, exercise_id: "review_sample" }).exercise_id).toBe(
      "review_sample",
    );
  });
  it("rejects an unsupported exercise identifier", () => {
    const invalid = {
      ...diagnosis,
      training_plan: [{ ...diagnosis.training_plan[0], exercise_id: "reroll_round_3" }],
    };
    expect(diagnosisReportSchema.shape.diagnosis.safeParse(invalid).success).toBe(false);
  });
});
