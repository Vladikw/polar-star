type Props = {
  size?: number;
  className?: string;
};

export default function Logo({ size = 28, className = '' }: Props) {
  return (
    <img
      src="/logo.svg"
      alt="Polar Star"
      width={size}
      height={size}
      className={`rounded-full ${className}`}
    />
  );
}