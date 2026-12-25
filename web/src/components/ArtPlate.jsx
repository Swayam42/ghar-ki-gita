export default function ArtPlate({ src, alt, className = "" }) {
  return (
    <figure className={`art-plate ${className}`}>
      <img src={src} alt={alt} />
    </figure>
  );
}
