import QtQuick
import Quickshell
import Quickshell.Io
import qs.Common
import qs.Services
import "Opening.js" as Opening

Item {
    id: root

    property var pluginService: null
    property string trigger: "?"
    property string lastQuery: ""
    property string asked: ""
    property string aiAnswer: ""
    // Where the answer comes from, and "none" when it only says that there is none.
    property string source: ""
    // The question that the answer belongs to.
    property string answered: ""
    // What the launcher says while there is no answer yet.
    readonly property string waiting: lastQuery !== answered ? I18n.trFor("beonuxAI", "Beonux AI looks for an answer.") : ""
    // The launcher shows this in full above its rows, which hold one line each.
    readonly property string answer: lastQuery === answered ? Opening.told(aiAnswer, source, appsFor(answered)) : ""
    property var searchHits: []

    Process {
        id: assistProc
        running: false
        onExited: if (root.asked !== root.lastQuery && !settled.running) root.ask()
        stdout: StdioCollector {
            onStreamFinished: {
                // The question changed meanwhile, so this answers another one.
                if (root.asked !== root.lastQuery)
                    return
                try {
                    const parsed = JSON.parse(this.text)
                    root.aiAnswer = parsed.answer || ""
                    root.source = parsed.source || ""
                    root.searchHits = parsed.related || []
                } catch (e) {
                    root.aiAnswer = this.text.trim()
                    root.source = ""
                }
                root.answered = root.asked
                // The launcher asks for the items once per question, and again when it is told.
                root.pluginService?.requestLauncherUpdate("beonuxAI")
            }
        }
    }

    Component.onCompleted: {
        if (pluginService) {
            trigger = pluginService.loadPluginData("beonuxAI", "trigger", "?")
        }
    }

    function appsFor(question) {
        return Opening.apps(question, DesktopEntries.applications.values)
    }

    function queryAssistant(q) {
        if (!q || q === root.lastQuery) return
        root.lastQuery = q
        settled.restart()
    }

    // The model takes seconds, so it hears a question once nobody types any
    // more, and one question at a time.
    function ask() {
        if (assistProc.running) {
            assistProc.signal(15)
            return
        }
        root.asked = root.lastQuery
        assistProc.command = ["beonux-assist", "ask", "--json", "--", root.asked]
        assistProc.running = true
    }

    Timer {
        id: settled
        interval: 500
        onTriggered: root.ask()
    }

    // Name asked for by the launcher of the shell
    function getItems(query) {
        const q = (query || "").trim()
        const items = []

        // Inline calculator for expressions like "= 24 * 60"
        if (q.startsWith("=") && q.length > 1) {
            const expr = q.slice(1).trim()
            if (/^[0-9+\-*/().\s%]+$/.test(expr)) {
                try {
                    const val = Function('"use strict"; return (' + expr + ')')()
                    items.push({
                        name: String(val),
                        icon: "material:calculate",
                        comment: I18n.trFor("beonuxAI", "Result of %1. Select to copy.").arg(expr),
                        action: "copy:" + String(val),
                        categories: ["Beonux AI"]
                    })
                } catch (e) {}
            }
        }

        // Natural-language system controls
        const ql = q.toLowerCase()
        const says = text => ql.length > 1 && I18n.trFor("beonuxAI", text).toLowerCase().includes(ql)
        if (!q || says("Switch to Dark Mode") || ql.includes("dark") || ql.includes("theme") || ql.includes("dusk")) {
            items.push({
                name: I18n.trFor("beonuxAI", "Switch to Dark Mode"),
                icon: "material:dark_mode",
                comment: I18n.trFor("beonuxAI", "Use the Dusk colours everywhere"),
                action: "exec:dms ipc call theme dark",
                categories: ["Beonux AI"]
            })
        }
        if (!q || says("Switch to Light Mode") || ql.includes("light") || ql.includes("porcelain") || ql.includes("theme")) {
            items.push({
                name: I18n.trFor("beonuxAI", "Switch to Light Mode"),
                icon: "material:light_mode",
                comment: I18n.trFor("beonuxAI", "Use the Porcelain colours everywhere"),
                action: "exec:dms ipc call theme light",
                categories: ["Beonux AI"]
            })
        }
        if (!q || says("Set Up Beonux AI") || ql.includes("setup") || ql.includes("model") || ql.includes("qwen") || ql.includes("download")) {
            items.push({
                name: I18n.trFor("beonuxAI", "Set Up Beonux AI"),
                icon: "material:download",
                comment: I18n.trFor("beonuxAI", "Download it once (1.12 GB), then use it without the internet"),
                action: "exec:beonux-terminal -e beonux-assist setup --window",
                categories: ["Beonux AI"]
            })
        }
        if (!q || says("Check This System") || ql.includes("status") || ql.includes("verity") || ql.includes("update")) {
            items.push({
                name: I18n.trFor("beonuxAI", "Check This System"),
                icon: "material:verified_user",
                comment: I18n.trFor("beonuxAI", "See the version and whether the system files are intact"),
                action: "exec:beonux-terminal -e sh -lc 'beonux-ctl status; read -r _'",
                categories: ["Beonux AI"]
            })
        }

        if (q.length >= 2 && !q.startsWith("=")) {
            queryAssistant(q)
            const ready = root.answered === q
            if (ready && root.answer) {
                items.unshift({
                    name: I18n.trFor("beonuxAI", "Copy this answer"),
                    icon: "material:content_copy",
                    comment: I18n.trFor("beonuxAI", "Answer from Beonux AI"),
                    action: "copy:" + root.answer,
                    categories: ["Beonux AI"]
                })
            }
            for (const hit of ready ? root.searchHits : []) {
                items.push({
                    name: hit.title || "",
                    icon: hit.kind === "app" ? "material:apps" : "material:description",
                    comment: hit.path || ("[" + (hit.kind || "item") + "]"),
                    action: hit.path ? ("exec:xdg-open '" + hit.path.replace(/'/g, "'\\''") + "'") : ("copy:" + (hit.title || "")),
                    categories: ["System Search"]
                })
            }
        }
        // Nothing opens by itself: a person chooses the row.
        items.unshift(...appsFor(q).map(app => ({
            name: I18n.trFor("beonuxAI", "Open %1").arg(app.name),
            icon: app.icon || "material:apps",
            comment: I18n.trFor("beonuxAI", "An app on this computer"),
            action: "open:" + app.id,
            categories: ["Beonux AI"]
        })))
        // The launcher leaves out what does not hold the words of the question, and an answer seldom does.
        return items.map((item, at) => Object.assign(item, { _preScored: 1000 - at }))
    }

    function executeItem(item) {
        if (!item || !item.action) return
        if (item.action.startsWith("copy:")) {
            Quickshell.execDetached(["wl-copy", item.action.slice(5)])
            ToastService.showInfo(I18n.trFor("beonuxAI", "Copied to clipboard"))
        } else if (item.action.startsWith("open:")) {
            const app = DesktopEntries.applications.values.find(one => one.id === item.action.slice(5))
            if (app)
                SessionService.launchDesktopEntry(app)
        } else if (item.action.startsWith("exec:")) {
            Quickshell.execDetached(["sh", "-lc", item.action.slice(5)])
        }
    }
}
