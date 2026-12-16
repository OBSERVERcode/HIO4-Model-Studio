import {t} from './i18n';
import {createContext,useContext} from 'react';
import {Field} from '@fluentui/react-components';
import Select from './SearchSelect';
export const CountryLanguageContext=createContext<{language:'zh'|'en';setLanguage:(v:'zh'|'en')=>void}>({language:'zh',setLanguage:()=>{}});
export function CountryLanguageSettings(){const {language,setLanguage}=useContext(CountryLanguageContext);return <Field label={t("国家名称语言")}><Select value={language} onChange={e=>setLanguage(e.target.value as 'zh'|'en')}><option value="zh">{t("中文 · TAG 中文")}</option><option value="en">English · TAG English</option></Select></Field>;}
