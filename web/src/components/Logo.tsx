import Image from 'next/image';

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className={`brand ${compact ? 'brand--compact' : ''}`}>
      <span className="brand__mark">
        <Image src="/aqldor-logo.webp" alt="Aqldor logotipi" width={72} height={72} priority />
      </span>
      {!compact && (
        <span className="brand__name">
          <strong>aqldor</strong>
          <small>ACADEMY</small>
        </span>
      )}
    </span>
  );
}
