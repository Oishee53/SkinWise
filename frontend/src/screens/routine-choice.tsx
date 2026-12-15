type Props = {
  onChoose: () => void;
};

/** Both choices lead to the same "coming soon" page until feature B is built. */
export function RoutineChoice({ onChoose }: Props) {
  return (
    <section>
      <h2>What would you like to do?</h2>
      <p>
        <button type="button" onClick={onChoose}>
          I have a routine
        </button>{" "}
        <button type="button" onClick={onChoose}>
          Start from scratch
        </button>
      </p>
    </section>
  );
}
