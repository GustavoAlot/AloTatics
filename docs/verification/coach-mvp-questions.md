# Coach MVP question set

These are authored manual acceptance questions, not recorded real-model results.
Use a new turn after deploying Coach 3.10. Review relevance, correct tool scope,
item identities and direct wording, in addition to numeric/evidence validation.
Do not require certainty, long disclaimers or a fixed response template.

| Question (pt-BR) | Expected data/behavior |
| --- | --- |
| Atualmente qual carry de custo 4 está melhor na nossa amostra? | `champion_roles`, `role=primary_carry`, `cost=4`, performance sort; show candidate, outcome and N; honor static-cost scope. |
| Qual composição é mais feita? | `compositions`, frequency; describe approximate core, not full official archetype. |
| Qual composição mais melhorou nas últimas partidas da amostra? | improvement; compare recent/previous halves, not patches. |
| E qual mais piorou? | deterioration; maintain the previous topic, do not restart personal diagnosis. |
| Em K/DA quem geralmente recebe os itens de carry? | `composition_roles`, primary role, reviewed trait alias; report equipment candidates. |
| E quem costuma ser o segundo carry? | secondary role in the same scope; preserve ties and sparse-data explanation if necessary. |
| Quem costuma ser o tanque dessa composição? | tank role in the same scope; avoid selecting the alphabetic composition anchor as proof. |
| Qual a melhor build observada para Ahri? | builds, Ahri alias, performance sort, prefer three item records; item_labels, stars, N. |
| Fúria do Cráquem é a mesma coisa que Mata-Gigantes? | Correctly distinguish reviewed identities; do not invent effects from the name. |
| Nessa composição, resultados melhores aparecem com mais itens de defesa ou dano? | composition_balance scoped to core/trait; compare observed groups, avoid claiming causal item priority. |

`test_meta_semantics.py` checks the deterministic data contracts with an owned cohort,
including role ties, static-cost boundaries, names, filters and context. It does
not prove that Gemini will select these tools or produce good prose. Existing
`scripts/review_answer.py` can package an actual saved answer with its execution
and rubric for manual review. Record genuine successes/failures after provider use;
never turn this table into a fabricated quality score.
