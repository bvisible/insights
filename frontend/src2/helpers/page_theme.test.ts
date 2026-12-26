//// Neoffice — added file (no upstream equivalent): the tests of page_theme.ts

import { beforeEach, describe, expect, it, vi } from 'vitest'
// before the page below replaces `document`, which vue reads as it loads
import 'vue'

type Listener = (event: any) => void

/** As much of a browser as the page's theme asks for. */
function openPage(theme: string | undefined, { systemIsDark = false, cockpit = '' } = {}) {
	const attributes = new Map<string, string>()
	const classes = new Set<string>()
	const watchers: (() => void)[] = []
	const system = { matches: systemIsDark, listeners: [] as Listener[] }
	const storageListeners: Listener[] = []
	const written: string[] = []

	const page = {
		getAttribute: (name: string) => attributes.get(name) ?? null,
		hasAttribute: (name: string) => attributes.has(name),
		setAttribute: (name: string, value: string) => {
			attributes.set(name, value)
			if (name === 'data-theme') watchers.forEach((tell) => tell())
		},
		classList: {
			toggle: (name: string, on: boolean) => (on ? classes.add(name) : classes.delete(name)),
		},
	}
	// what frappe-ui leaves before us
	attributes.set('data-theme', 'light')
	if (cockpit) attributes.set('data-theme-mode', cockpit)

	vi.stubGlobal('document', { documentElement: page })
	vi.stubGlobal('localStorage', {
		setItem: (key: string) => written.push(key),
		getItem: () => null,
	})
	vi.stubGlobal('window', {
		page_theme: theme,
		matchMedia: () => ({
			get matches() {
				return system.matches
			},
			addEventListener: (_: string, listener: Listener) => system.listeners.push(listener),
		}),
		addEventListener: (name: string, listener: Listener) => {
			if (name === 'storage') storageListeners.push(listener)
		},
	})
	vi.stubGlobal(
		'MutationObserver',
		class {
			constructor(private tell: () => void) {}
			observe() {
				watchers.push(this.tell)
			}
		},
	)

	return {
		page,
		written,
		theme: () => attributes.get('data-theme'),
		mode: () => attributes.get('data-theme-mode'),
		hasDarkClass: () => classes.has('dark'),
		turnSystem(isDark: boolean) {
			system.matches = isDark
			system.listeners.forEach((listener) => listener({}))
		},
		otherTabChooses: (mode: string | null) =>
			storageListeners.forEach((listener) =>
				listener({ key: 'neocockpit-colormode', newValue: mode }),
			),
	}
}

async function follow() {
	const module = await import('./page_theme')
	module.followReaderTheme()
	return module.pageIsDark
}

describe('the theme of the page', () => {
	beforeEach(() => {
		vi.resetModules()
		vi.unstubAllGlobals()
	})

	it('is the reader’s desk theme, whatever the computer says', async () => {
		let browser = openPage('dark')
		let isDark = await follow()
		expect([browser.theme(), browser.hasDarkClass(), isDark.value]).toEqual([
			'dark',
			true,
			true,
		])

		vi.resetModules()
		browser = openPage('light', { systemIsDark: true })
		isDark = await follow()
		expect([browser.theme(), browser.hasDarkClass(), isDark.value]).toEqual([
			'light',
			false,
			false,
		])
	})

	it('follows the computer for a reader who chose Automatic, also while the page is open', async () => {
		const browser = openPage('system', { systemIsDark: true })
		const isDark = await follow()
		expect(browser.theme()).toBe('dark')
		browser.turnSystem(false)
		expect([browser.theme(), isDark.value]).toEqual(['light', false])
	})

	it('does not follow the computer for a reader who chose', async () => {
		const browser = openPage('light')
		await follow()
		browser.turnSystem(true)
		expect(browser.theme()).toBe('light')
	})

	it('is light when the page does not say', async () => {
		const browser = openPage(undefined, { systemIsDark: true })
		await follow()
		expect(browser.theme()).toBe('light')
	})

	it('leaves the last word to the cockpit', async () => {
		const browser = openPage('dark', { cockpit: 'light', systemIsDark: true })
		const isDark = await follow()
		expect(browser.theme()).toBe('light')
		// the switch of its menu
		browser.page.setAttribute('data-theme-mode', 'dark')
		browser.page.setAttribute('data-theme', 'dark')
		expect([isDark.value, browser.hasDarkClass()]).toEqual([true, true])
	})

	it('takes the choice made in another tab, also after the cockpit has left the page', async () => {
		let browser = openPage('light')
		await follow()
		browser.otherTabChooses('dark')
		expect(browser.theme()).toBe('dark')

		vi.resetModules()
		browser = openPage('light', { cockpit: 'light', systemIsDark: true })
		await follow()
		browser.otherTabChooses('system')
		expect([browser.theme(), browser.mode()]).toEqual(['dark', 'automatic'])
		browser.otherTabChooses(null)
		expect(browser.theme()).toBe('dark')
	})

	it('writes nothing in the memory the other apps of the site read', async () => {
		const browser = openPage('dark')
		await follow()
		expect(browser.written).toEqual([])
	})
})
