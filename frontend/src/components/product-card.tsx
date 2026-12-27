import type { Recommendation } from "../api/client";
import { CategoryIcon } from "./product-parts";
import { Reviews } from "./reviews";
import { WhyItFits } from "./why-it-fits";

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
      <div className="product-head">
        <CategoryIcon category={rec.category} />
        <h4>
          {rec.rank}. {product.name}
        </h4>
      </div>
      <p>
        <strong className="price">{price(product.price_bdt)}</strong>
        {product.sample && <span className="tag"> Sample data</span>}
        {product.shop_url && (
          <>
            {" · "}
            <a href={product.shop_url} target="_blank" rel="noopener noreferrer">
              See it at Skinnora
            </a>
          </>
        )}
        {product.other_shop_url && (
          <>
            {" · "}
            <a href={product.other_shop_url} target="_blank" rel="noopener noreferrer">
              See it at SkincareBD
            </a>{" "}
            <span className="small">(check the price there)</span>
          </>
        )}
      </p>
      <p>
        {rec.reason}
        {rec.reason_is_ai && <span className="small"> (explained by AI)</span>}
      </p>
      <WhyItFits rec={rec} />
      {rec.ai_caution && <p className="small">AI note: {rec.ai_caution}</p>}
      <ul className="small cautions">
        {rec.cautions.map((caution) => (
          <li key={caution}>{caution}</li>
        ))}
      </ul>
      {!product.sample && <Reviews reviews={product.reviews} />}
      {children}
    </article>
  );
}
