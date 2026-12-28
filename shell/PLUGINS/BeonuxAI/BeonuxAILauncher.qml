import QtQuick
import Quickshell
import Quickshell.Io
import qs.Services

Item {
    id: root

    property var pluginService: null
    property string trigger: "?"
    property string lastQuery: ""
    property string asked: ""
    property string aiAnswer: ""
    property var searchHits: []

    signal itemsChanged()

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
                    root.searchHits = parsed.related || []
                } catch (e) {
                    root.aiAnswer = this.text.trim()
                }
                root.itemsChanged()
            }
        }
    }

    Component.onCompleted: {
        if (pluginService) {
            trigger = pluginService.loadPluginData("beonuxAI", "trigger", "?")
        }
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
                        comment: "Result of " + expr + ". Select to copy.",
                        action: "copy:" + String(val),
                        categories: ["Beonux AI"]
                    })
                } catch (e) {}
            }
        }

        // Natural-language system controls
        const ql = q.toLowerCase()
        if (!q || ql.includes("dark") || ql.includes("theme") || ql.includes("dusk")) {
            items.push({
                name: "Switch to Dark Mode",
                icon: "material:dark_mode",
                comment: "Use the Dusk colours everywhere",
                action: "exec:dms ipc call theme dark",
                categories: ["Beonux AI"]
            })
        }
        if (!q || ql.includes("light") || ql.includes("porcelain") || ql.includes("theme")) {
            items.push({
                name: "Switch to Light Mode",
                icon: "material:light_mode",
                comment: "Use the Porcelain colours everywhere",
                action: "exec:dms ipc call theme light",
                categories: ["Beonux AI"]
            })
        }
        if (!q || ql.includes("setup") || ql.includes("model") || ql.includes("qwen") || ql.includes("download")) {
            items.push({
                name: "Set Up Beonux AI",
                icon: "material:download",
                comment: "Download it once (1.12 GB), then use it without the internet",
                action: "exec:kitty -e sh -lc 'beonux-assist setup; echo \"\"; read -r _'",
                categories: ["Beonux AI"]
            })
        }
        if (!q || ql.includes("status") || ql.includes("verity") || ql.includes("update")) {
            items.push({
                name: "Check This System",
                icon: "material:verified_user",
                comment: "See the version and whether the system files are intact",
                action: "exec:kitty -e sh -lc 'beonux-ctl status; read -r _'",
                categories: ["Beonux AI"]
            })
        }

        if (q.length >= 2 && !q.startsWith("=")) {
            queryAssistant(q)
            if (root.aiAnswer) {
                items.unshift({
                    name: root.aiAnswer,
                    icon: "material:auto_awesome",
                    comment: "Answer from Beonux AI. Select to copy.",
                    action: "copy:" + root.aiAnswer,
                    categories: ["Beonux AI"]
                })
            }
            for (const hit of root.searchHits) {
                items.push({
                    name: hit.title || "",
                    icon: hit.kind === "app" ? "material:apps" : "material:description",
                    comment: hit.path || ("[" + (hit.kind || "item") + "]"),
                    action: hit.path ? ("exec:xdg-open '" + hit.path.replace(/'/g, "'\\''") + "'") : ("copy:" + (hit.title || "")),
                    categories: ["System Search"]
                })
            }
        }
        return items
    }

    function executeItem(item) {
        if (!item || !item.action) return
        if (item.action.startsWith("copy:")) {
            Quickshell.execDetached(["wl-copy", item.action.slice(5)])
            ToastService.showInfo("Copied to clipboard")
        } else if (item.action.startsWith("exec:")) {
            Quickshell.execDetached(["sh", "-lc", item.action.slice(5)])
        }
    }
}
