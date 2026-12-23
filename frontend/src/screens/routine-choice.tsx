type Props = {
  onHaveRoutine: () => void;
  onScratch: () => void;
  /** Set while the user has no profile yet: searches need one. */
  onProfile?: (() => void) | null;
};

/** After a pass: check the products you use now, or build a routine from scratch. */
export function RoutineChoice({ onHaveRoutine, onScratch, onProfile }: Props) {
  return (
    <section className="card">
      <h2>What would you like to do?</h2>
      <div className="actions">
        <button type="button" className="primary" onClick={onHaveRoutine}>
          I have a routine
        </button>
        <button type="button" onClick={onScratch}>
          Start from scratch
        </button>
      </div>
      {onProfile && (
        <div className="choice-extra">
          <p>Before we can suggest products, we need your skin profile.</p>
          <button type="button" onClick={onProfile}>
            Open my skin profile
          </button>
        </div>
      )}
    </section>
  );
}
