import type { Recommendation } from "../api/client";

type Props = {
  rec: Recommendation;
  children?: React.ReactNode;
};

function price(value: number | null): string {
  return value === null ? "Price unknown" : `৳${value.toLocaleString("en-US")}`;
}

/** One result: name, price, why it fits and the fixed cautions. AI text is labelled. */
export function ProductCard({ rec, children }: Props) {
  const product = rec.product;
  return (
    <article className="card" aria-label={product.name}>
      <h4>
        {rec.rank}. {product.name}
      </h4>
      <p>
        {price(product.price_bdt)}
        {product.sample && <span className="tag"> Sample data</span>}
        {product.shop_url && (
          <>
            {" · "}
            <a href={product.shop_url} target="_blank" rel="noopener noreferrer">
              See it in the shop
            </a>
          </>
        )}
      </p>
      <p>
        {rec.reason}
        {rec.reason_is_ai && <span className="small"> (explained by AI)</span>}
      </p>
      {rec.ai_caution && <p className="small">AI note: {rec.ai_caution}</p>}
      <ul className="small">
        {rec.cautions.map((caution) => (
          <li key={caution}>{caution}</li>
        ))}
      </ul>
      {children}
    </article>
  );
}
