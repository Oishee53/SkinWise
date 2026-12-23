import type { AssessmentResult } from "../api/client";

const TAG_LABELS: Record<string, string> = {
  RETINOID: "Retinoids",
  EXFOLIATING_ACID: "Exfoliating acids",
  SALICYLIC_ACID: "Salicylic acid",
  HYDROQUINONE: "Hydroquinone",
  BENZOYL_PEROXIDE: "Benzoyl peroxide",
  VITAMIN_C: "Vitamin C",
  DRYING_CLEANSING_AGENT: "Drying cleansing agents",
  FRAGRANCE: "Fragrance",
  MINERAL_UV_FILTER: "Mineral UV filters",
  PREGNANCY_AVOID: "Ingredients on our pregnancy avoid list",
  PREGNANCY_PREFERRED: "Ingredients usually preferred in pregnancy",
};

type Props = {
  result: AssessmentResult;
  onContinue: () => void;
};

/** DRAFT wording. Says what will be left out and why, then lets the user go on. */
export function Caution({ result, onContinue }: Props) {
  const { exclusions } = result;
  return (
    <section className="card">
      <h2>We will be careful</h2>
      <p>Because of your answers, SkinWise will follow these limits:</p>
      <ul>
        {result.findings.map((finding) => (
          <li key={finding.rule_id}>{finding.message}</li>
        ))}
      </ul>
      {exclusions.excluded_tags.length > 0 && (
        <>
          <h3>Left out</h3>
          <ul>
            {exclusions.excluded_tags.map((tag) => (
              <li key={tag}>{TAG_LABELS[tag] ?? tag}</li>
            ))}
          </ul>
        </>
      )}
      {exclusions.no_targeted_actives && <p>Basics only: no targeted treatments.</p>}
      {exclusions.prefer_mineral_sunscreen && <p>Mineral sunscreen will come first.</p>}
      {exclusions.notes.length > 0 && (
        <ul>
          {exclusions.notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      )}
      <p>
        <button type="button" className="primary" onClick={onContinue}>
          Continue
        </button>
      </p>
    </section>
  );
}
