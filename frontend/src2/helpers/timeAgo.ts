//// Neoffice — added file (no upstream equivalent): « il y a 2 semaines » for a French reader. Upstream takes
//// VueUse's `useTimeAgo` as it is, and its words are English whatever the language, so a French page listed
//// « 2 weeks ago » and « last month » in the middle of its French columns (neoffice-maintenance#1354).
//// The words come from the browser (`Intl.RelativeTimeFormat`), in the reader's language: nothing to translate.
import {
	formatTimeAgo,
	useTimeAgo as useTimeAgoInEnglish,
	type MaybeRefOrGetter,
	type UseTimeAgoMessages,
	type UseTimeAgoUnitNamesDefault,
} from '@vueuse/core'

/** The reader's language, written in the page by `insights/www/_insights.py`; the desk's own on an island. */
function readerLanguage(): string {
	if (typeof window === 'undefined') return 'en'
	const page = window as any
	const language = page.user_lang || page.frappe?.boot?.lang || 'en'
	// Frappe writes « pt_BR » where a browser reads « pt-BR ».
	return String(language).replace('_', '-')
}

/** The words of VueUse's « time ago » in one language; nothing for English, which keeps upstream's own. */
export function timeAgoMessages(
	language: string,
): UseTimeAgoMessages<UseTimeAgoUnitNamesDefault> | undefined {
	if (language.toLowerCase().startsWith('en')) return undefined
	let words: Intl.RelativeTimeFormat
	try {
		words = new Intl.RelativeTimeFormat(language, { numeric: 'auto' })
	} catch {
		return undefined
	}
	const unit = (name: Intl.RelativeTimeFormatUnit) => (count: number, past: boolean) =>
		words.format(past ? -count : count, name)
	return {
		justNow: words.format(0, 'second'),
		// Each unit says the whole sentence, « il y a » or « dans » included.
		past: (sentence) => String(sentence),
		future: (sentence) => String(sentence),
		second: unit('second'),
		minute: unit('minute'),
		hour: unit('hour'),
		day: unit('day'),
		week: unit('week'),
		month: unit('month'),
		year: unit('year'),
		invalid: '',
	}
}

/** VueUse's `useTimeAgo`, in the reader's language. */
export function useTimeAgo(time: MaybeRefOrGetter<Date | number | string>) {
	const messages = timeAgoMessages(readerLanguage())
	return messages ? useTimeAgoInEnglish(time, { messages }) : useTimeAgoInEnglish(time)
}

/** The same words for a date that is read once, as in a list's row. */
export function timeAgo(date: Date | number | string): string {
	const messages = timeAgoMessages(readerLanguage())
	return formatTimeAgo(new Date(date), messages ? { messages } : {})
}
