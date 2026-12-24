import type { Product } from "../api/client";

type Review = Product["reviews"][number];

function Notes({ title, reviews }: { title: string; reviews: Review[] }) {
  if (reviews.length === 0) return null;
  return (
    <>
      <h5>{title}</h5>
      <ul aria-label={title}>
        {reviews.map((review) => (
          <li key={review.summary}>
            {review.who}: {review.summary}{" "}
            <a href={review.url} target="_blank" rel="noopener noreferrer">
              Read the reviews
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}

/** Buyer opinions, checked by hand. They never change what is suggested or its order. */
export function Reviews({ reviews }: { reviews: Review[] }) {
  if (reviews.length === 0) return <p className="small">We have not found reviews yet.</p>;
  return (
    <section className="reviews small" aria-label="What buyers said">
      <Notes title="People liked" reviews={reviews.filter((review) => review.liked)} />
      <Notes title="People complained about" reviews={reviews.filter((review) => !review.liked)} />
      <p>
        Summaries in our own words. These are personal opinions, not medical advice, and your skin
        may react differently.
      </p>
    </section>
  );
}
