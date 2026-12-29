import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import qs.Common
import qs.Widgets

Column {
    id: root
    spacing: Theme.spacingM

    property var pluginService: null
    property bool allowFileRead: true
    property bool allowSettingsWrite: false
    property string excludedPathInput: ""

    // Show the saved choices, not the defaults.
    Process {
        running: true
        command: ["beonux-assist", "policy"]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const saved = JSON.parse(this.text)
                    root.allowFileRead = saved.allow_file_read
                    root.allowSettingsWrite = saved.allow_settings_write
                } catch (e) {
                    console.warn("Beonux AI: the saved permissions could not be read")
                }
            }
        }
    }

    DLabel {
        text: "Beonux AI"
        font.pixelSize: Theme.fontSizeLarge
        font.bold: true
    }

    CheckBox {
        text: I18n.trFor("beonuxAI", "Let Beonux AI and search read files in your home folder")
        checked: root.allowFileRead
        onToggled: {
            root.allowFileRead = checked
            checked = Qt.binding(() => root.allowFileRead)
            Quickshell.execDetached(["beonux-assist", "policy", "--allow-read", checked ? "true" : "false"])
        }
    }

    CheckBox {
        text: I18n.trFor("beonuxAI", "Let Beonux AI change system settings when you ask")
        checked: root.allowSettingsWrite
        onToggled: {
            root.allowSettingsWrite = checked
            checked = Qt.binding(() => root.allowSettingsWrite)
            Quickshell.execDetached(["beonux-assist", "policy", "--allow-write", checked ? "true" : "false"])
        }
    }

    Row {
        spacing: 8
        TextField {
            id: exclField
            placeholderText: I18n.trFor("beonuxAI", "A folder to leave out, such as ~/Private")
            width: 260
            text: root.excludedPathInput
            onTextChanged: root.excludedPathInput = text
        }
        Button {
            text: I18n.trFor("beonuxAI", "Leave Out")
            onClicked: {
                if (root.excludedPathInput.trim().length > 0) {
                    Quickshell.execDetached(["beonux-assist", "policy", "--exclude", root.excludedPathInput.trim()])
                    root.excludedPathInput = ""
                }
            }
        }
    }
}
