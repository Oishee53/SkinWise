type Props = {
  onHaveRoutine: () => void;
  onScratch: () => void;
};

/** After a pass: check the products you use now, or build a routine from scratch. */
export function RoutineChoice({ onHaveRoutine, onScratch }: Props) {
  return (
    <section>
      <h2>What would you like to do?</h2>
      <p>
        <button type="button" onClick={onHaveRoutine}>
          I have a routine
        </button>{" "}
        <button type="button" onClick={onScratch}>
          Start from scratch
        </button>
      </p>
    </section>
  );
}
