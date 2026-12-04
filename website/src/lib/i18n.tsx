import { createContext, useContext, useState, type ReactNode } from 'react'

export type Lang = 'en' | 'hi'
const dict = {
  en: {
    'nav.home': 'Home', 'nav.explorer': 'Brain Explorer', 'nav.analyze': 'Analyze', 'nav.catalog': 'Findings',
    'nav.how': 'How it works', 'nav.team': 'Team', 'nav.resources': 'Resources',
    'hero.title': 'Head CT triage that stays on the hospital’s own computer.',
    'hero.sub': 'An offline research prototype that flags bleeds, midline shift and other findings on head CT, adds MRI tumour screening, and drafts a note in English and Hindi for a doctor to confirm.',
    'hero.hi': 'सिर के CT में खून का रिसाव और दबाव के संकेत पहचानने वाला, इंटरनेट के बिना चलने वाला शोध प्रोटोटाइप।',
    'hero.cta1': 'Try a demo case', 'hero.cta2': 'Explore the brain',
    'hero.hint': 'Select a region of the brain',
    'home.hero.titleFirst': 'See the brain.', 'home.hero.titleSecond': 'Read the signal.',
    'home.hero.sub': 'A quiet interface for serious imaging.',
    'home.hero.cta1': 'Try the demo', 'home.hero.cta2': 'Explore the brain',
    'home.hero.disclaimer': 'This is not a medical device. Read the draft, then let a doctor confirm the scan.',
  },
  hi: {
    'nav.home': 'होम', 'nav.explorer': 'ब्रेन एक्सप्लोरर', 'nav.analyze': 'जाँच करें', 'nav.catalog': 'निष्कर्ष सूची',
    'nav.how': 'कैसे काम करता है', 'nav.team': 'टीम', 'nav.resources': 'संसाधन',
    'hero.title': 'सिर के CT की प्राथमिकता जाँच, अस्पताल के अपने कंप्यूटर पर।',
    'hero.sub': 'एक ऑफ़लाइन शोध प्रोटोटाइप जो सिर के CT में रक्तस्राव, मिडलाइन शिफ्ट जैसे संकेत चिह्नित करता है, MRI में ट्यूमर स्क्रीनिंग करता है, और डॉक्टर की पुष्टि के लिए हिंदी-अंग्रेज़ी में नोट का मसौदा बनाता है।',
    'hero.hi': 'सिर के CT में खून का रिसाव और दबाव के संकेत पहचानने वाला, इंटरनेट के बिना चलने वाला शोध प्रोटोटाइप।',
    'hero.cta1': 'डेमो केस आज़माएँ', 'hero.cta2': 'मस्तिष्क देखें',
    'hero.hint': 'मस्तिष्क का कोई हिस्सा चुनें',
    'home.hero.titleFirst': 'मस्तिष्क को देखें।', 'home.hero.titleSecond': 'संकेत को पढ़ें।',
    'home.hero.sub': 'गंभीर इमेजिंग के लिए एक शांत interface।',
    'home.hero.cta1': 'डेमो आज़माएँ', 'home.hero.cta2': 'मस्तिष्क देखें',
    'home.hero.disclaimer': 'यह medical device नहीं है। नोट के मसौदे को पढ़ें, फिर डॉक्टर से स्कैन की पुष्टि कराएँ।',
  },
} as const
type Key = keyof (typeof dict)['en']
const Ctx = createContext<{ lang: Lang; setLang: (l: Lang) => void; t: (k: Key) => string }>({ lang: 'en', setLang: () => {}, t: (k) => k })
export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(() => {
    try { return (localStorage.getItem('lang') as Lang) || 'en' } catch { return 'en' }
  })
  const setLang = (l: Lang) => { setLangState(l); try { localStorage.setItem('lang', l) } catch {} document.documentElement.lang = l }
  return <Ctx.Provider value={{ lang, setLang, t: (k) => dict[lang][k] }}>{children}</Ctx.Provider>
}
export const useLang = () => useContext(Ctx)
