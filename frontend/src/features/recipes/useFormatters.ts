import { useTranslation } from 'react-i18next';

export function useFormatters() {
  const { i18n } = useTranslation();
  const language = i18n.language;

  return {
    money: (amount: number, currency: string) =>
      new Intl.NumberFormat(language, {
        style: 'currency',
        currency,
        maximumFractionDigits: 2,
        minimumFractionDigits: 0,
      }).format(amount),
    date: (iso: string) =>
      new Intl.DateTimeFormat(language, { dateStyle: 'medium' }).format(new Date(iso)),
    stars: (value: number) => `★ ${new Intl.NumberFormat(language).format(value)}/5`,
  };
}
