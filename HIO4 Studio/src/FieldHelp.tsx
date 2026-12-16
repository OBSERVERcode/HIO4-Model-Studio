import fields from '../shared/route_fields.json';
import englishFields from './fieldHelp.en.json';
import {t, uiLanguage} from './i18n';

const detailsByKey = new Map(fields.map(field => [field.key, field]));
const translations: Readonly<Record<string, {label: string; meaning: string}>> = englishFields;

export default function FieldHelp({field, label}: {field: string; label?: string}) {
  const info = detailsByKey.get(field);
  const english = uiLanguage() === 'en';
  const details = (english ? translations[field] : undefined) ?? info;
  const punctuation = english ? '. ' : '。';
  return <span title={details?.meaning}>
    {label || details?.label || field} <code>{field}</code>
    {details && info && <small style={{display: 'block', fontWeight: 400, marginTop: 4}}>
      {details.meaning.replace(/[.。]$/, '')}{punctuation}{t(info.require)}{punctuation.trimEnd()}
    </small>}
  </span>;
}
