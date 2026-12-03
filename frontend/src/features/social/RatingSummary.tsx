import { useTranslation } from 'react-i18next';

export function RatingSummary({ average, count }: { average: number | null; count: number }) {
  const { t, i18n } = useTranslation();

  if (average === null) return <span>{t('social.notRated')}</span>;

  const formatted = new Intl.NumberFormat(i18n.language, {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  }).format(average);

  return (
    <span>
      ★ {formatted} · {t('social.ratings', { count })}
    </span>
  );
}
