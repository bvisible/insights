//// Neoffice — added file (no upstream equivalent): the light or the dark of the page, from the reader's desk theme.
//// Upstream opens Insights light until somebody turns its own switch, which our menu does not show, so a page without
//// the cockpit (a workbook, a shared dashboard) stayed light beside a dark desk. The server says the reader's theme in
//// the page (`insights/www/_insights.py`); where the cockpit is mounted it writes the same choice, and its word wins.
//// Delete it if upstream follows User.desk_theme by itself.

import { readonly, ref } from 'vue'

/** What a person chose: « Automatic » on the desk is « system » here. */
type ThemeMode = 'light' | 'dark' | 'system'

declare global {
	interface Window {
		page_theme?: string
	}
}

// The cockpit writes both on <html>: the choice, in Frappe's words, and the theme it comes to.
const MODE_ATTRIBUTE = 'data-theme-mode'
const THEME_ATTRIBUTE = 'data-theme'
// Where the cockpit of another tab writes a new choice.
const COCKPIT_KEY = 'neocockpit-colormode'

function toMode(value: string | null | undefined): ThemeMode {
	if (value === 'automatic' || value === 'system') return 'system'
	return value === 'dark' ? 'dark' : 'light'
}

const dark = ref(false)

/** Whether the page is dark now, whoever made it so. */
export const pageIsDark = readonly(dark)

/**
 * Paints the page in the reader's theme and keeps it there. To call once, after frappe-ui's `useColorScheme()`,
 * which writes its own answer on the page. frappe-ui keeps that answer in the browser under a name that CRM,
 * Helpdesk and the courses read too: nothing is written there, so a workbook does not change how they open.
 */
export function followReaderTheme() {
	const page = document.documentElement
	const systemIsDark = window.matchMedia('(prefers-color-scheme: dark)')
	let chosen = toMode(window.page_theme)

	const readPage = () => {
		dark.value = page.getAttribute(THEME_ATTRIBUTE) === 'dark'
		page.classList.toggle('dark', dark.value)
	}
	const paint = () => {
		const cockpit = page.getAttribute(MODE_ATTRIBUTE)
		const mode = cockpit ? toMode(cockpit) : chosen
		const isDark = mode === 'system' ? systemIsDark.matches : mode === 'dark'
		page.setAttribute(THEME_ATTRIBUTE, isDark ? 'dark' : 'light')
		readPage()
	}

	paint()
	new MutationObserver(readPage).observe(page, { attributeFilter: [THEME_ATTRIBUTE] })
	systemIsDark.addEventListener('change', paint)
	window.addEventListener('storage', (event) => {
		if (event.key !== COCKPIT_KEY || !event.newValue) return
		chosen = toMode(event.newValue)
		// Left by a cockpit this page no longer shows: it would keep the choice made before.
		if (page.hasAttribute(MODE_ATTRIBUTE)) {
			page.setAttribute(MODE_ATTRIBUTE, chosen === 'system' ? 'automatic' : chosen)
		}
		paint()
	})
}
