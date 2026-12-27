import { createResource } from 'frappe-ui'
//// Neoffice — `shallowRef`, for the catalogue below
import { shallowRef, type App } from 'vue'

//// Neoffice — the catalogue arrives after the page has started to draw, and `window.translatedMessages` tells nobody.
//// A `computed` that read a word before then kept it in English until something else changed: « Refresh » on a shared
//// dashboard, so on the picture of every dashboard too (neoffice-maintenance#1354). Every word reads this counter, so
//// what was drawn in English is drawn again when the catalogue is there. To drop once upstream's is reactive.
const catalogueArrivals = shallowRef(0)

function getTranslatedMessage(message: string): string {
	void catalogueArrivals.value //// Neoffice — see above
	// Module-scope option lists call this while they are being defined, so it
	// runs wherever a module is loaded — including a test runner with no window.
	if (typeof window === 'undefined') return message
	const translatedMessages = (('translatedMessages' in window
		? window['translatedMessages']
		: null) ?? {}) as Record<string, string>
	return translatedMessages[message] || message
}

function translate(message: string): string
function translate(message: string, ...args: string[]): string
//// Neoffice — Frappe's own form too: the shared components of `@framework/ui` call the page's `__` with a list of
//// replacements (or null) and a context, and read « J'aime » for the « Like » of a filter without it.
function translate(message: string, replacements: unknown[] | null, context?: string | null): string
function translate(message: string, ...args: unknown[]): string {
	if (args[0] === null || Array.isArray(args[0])) {
		const [replacements, context] = args as [unknown[] | null, string?]
		const key = `${message}:${context}`
		const inContext = context ? getTranslatedMessage(key) : key
		return fill(
			inContext === key ? getTranslatedMessage(message) : inContext,
			replacements ?? [],
		)
	}
	const translatedMessage = getTranslatedMessage(message)
	if (args.length === 0) {
		return translatedMessage
	}
	return fill(translatedMessage, args)
}

//// Neoffice — upstream's replacement, on its own for the two forms above
function fill(translatedMessage: string, args: unknown[]): string {
	return translatedMessage.replace(/{(\d+)}/g, function (match, index) {
		//// Neoffice — Frappe's form may bring a number
		return typeof args[index] != 'undefined' ? String(args[index]) : match
	})
}

export const __ = translate

/**
 * A table of translated strings, built when it is first read rather than when
 * the module defining it loads.
 *
 * Translations arrive asynchronously, so a `const` whose values are `__()` calls
 * is evaluated before any of them and stays English for the session. This reads
 * them at call time and rebuilds when a new set arrives.
 */
export function translatedTable<T>(build: () => T): () => T {
	let messages: unknown
	let table: T | undefined
	return () => {
		//// Neoffice — see `catalogueArrivals`: the table already built reads no word, so it says here what it waits for
		void catalogueArrivals.value
		const current =
			typeof window === 'undefined' ? undefined : (window as any).translatedMessages
		if (table === undefined || messages !== current) {
			messages = current
			table = build()
		}
		return table
	}
}

//// Neoffice — the words the page brought, upstream has none: they are of this very visit, when the first catalogue to
//// arrive is the copy the browser kept of the last one, maybe in another language or from before an update
function fetchTranslations(pageWords?: Record<string, string>) {
	createResource({
		url: 'insights.api.translations.get_translations',
		method: 'GET',
		cache: 'translations',
		auto: true,
		transform(data: Record<string, string>) {
			//// Neoffice — see `pageWords` above, then `catalogueArrivals`
			;(window as any).translatedMessages = Object.assign(data, pageWords)
			catalogueArrivals.value++
		},
	})
}

/**
 * Install this app's `__` for templates.
 *
 * The SPA and every island install it, because a host can bring its own `__`.
 * Desk gives an island `frappe._` through `SetVueGlobals`. That one replaces
 * `{0}` only when it gets an object of replacements. Insights passes arguments
 * positionally, so with desk's `__` the `{0}` would show on the page as is.
 */
export function installTranslate(app: App<Element>) {
	app.config.globalProperties.__ = translate
}

export function translationPlugin(app: App<Element>) {
	installTranslate(app)
	const windowObj = window as any
	windowObj.__ = translate
	//// Neoffice — upstream fetches only when the page brings no word. Ours brings Insights' own (`get_page_words`), so
	//// that a word read once, while a screen is set up, is not kept in English; the catalogue still brings the others,
	//// those of the shared components.
	fetchTranslations(windowObj.translatedMessages)
}

declare module '@vue/runtime-core' {
	interface ComponentCustomProperties {
		__: typeof translate
	}
}
