import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import GP36
import "."

// Sessions: a library on the left, an editor on the right with ONE timeline that moves video, boxes and plots.
Item {
    id: page
    property var snap: ({})
    readonly property var ctl: pages.sessions
    readonly property var r: ctl.replay
    function fmtT(t) { if (t === undefined || t === null) return "-"; var m = Math.floor(t / 60); var s = t - m * 60; return m + ":" + (s < 10 ? "0" : "") + s.toFixed(2) }
    Connections { target: app; function onSnapChanged() { if (!page.snap.rec || page.snap.rec.on !== page._wasRec) { page._wasRec = page.snap.rec ? page.snap.rec.on : false; page.ctl.refresh() } } }
    property bool _wasRec: false

    Shortcut { enabled: page.visible && page.r.loaded; sequences: ["Right"]; onActivated: page.ctl.stepFrame(1) }
    Shortcut { enabled: page.visible && page.r.loaded; sequences: ["Left"]; onActivated: page.ctl.stepFrame(-1) }
    Shortcut { enabled: page.visible && page.r.loaded; sequences: ["P"]; onActivated: page.r.playing ? page.ctl.pause() : page.ctl.play() }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 16

        // ---- library ----
        ColumnLayout {
            Layout.preferredWidth: 340; Layout.maximumWidth: 340; Layout.fillHeight: true
            spacing: 8
            Text { text: "Sessions"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
            Field { Layout.fillWidth: true; placeholderText: "Search name or notes"; onTextChanged: page.ctl.setFilter(text) }
            Text { visible: page.ctl.recoveredMsg !== ""; Layout.fillWidth: true; wrapMode: Text.WordWrap; text: page.ctl.recoveredMsg; color: Theme.text; font.family: Theme.fBody; font.pixelSize: Theme.tCaption }
            ListView {
                id: lib
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true
                spacing: 4
                model: page.ctl.sessions
                ScrollBar.vertical: ScrollBar {}
                delegate: AbstractButton {
                    id: sd
                    width: lib.width - 8; height: 76
                    focusPolicy: Qt.StrongFocus
                    hoverEnabled: true
                    onClicked: page.ctl.select(modelData.path)
                    Accessible.name: modelData.name
                    readonly property bool sel: page.r.loaded && page.r.folder === modelData.folder
                    background: Rectangle {
                        color: sd.sel ? Theme.raised : (sd.hovered ? Theme.surface : "transparent")
                        border.width: 1; border.color: sd.sel ? Theme.accent : Theme.line; radius: Theme.radius
                        Rectangle { anchors.fill: parent; anchors.margins: -3; color: "transparent"; border.width: 2; border.color: Theme.accent; visible: sd.visualFocus }
                    }
                    contentItem: Row {
                        padding: 6; spacing: 10
                        Image { width: 85; height: 64; fillMode: Image.PreserveAspectCrop; asynchronous: true; cache: false; source: modelData.thumb + "?" + (modelData.frames || 0); sourceSize.width: 170 }
                        Column {
                            width: sd.width - 85 - 32; spacing: 2
                            Text { width: parent.width; text: modelData.name; elide: Text.ElideMiddle; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tLabel }
                            Text { width: parent.width; text: modelData.created.replace("T", "  "); color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tCaption - 1 }
                            Row {
                                spacing: 8
                                Text { text: modelData.duration !== undefined && modelData.duration !== null ? modelData.duration.toFixed(0) + " s" : (modelData.status === "recording" ? "recording" : "-"); color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tCaption - 1 }
                                Text { text: modelData.status === "recovered" ? "recovered" : ""; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tCaption - 1; font.bold: true }
                                Text { text: modelData.simulated ? "SIMULATED" : ""; color: Theme.text2; font.family: Theme.fLabel; font.pixelSize: Theme.tCaption - 1 }
                            }
                        }
                    }
                }
                EmptyState {
                    anchors.fill: parent
                    visible: lib.count === 0
                    icon: "sessions"
                    title: "No recordings yet"
                    body: "Press Record (Ctrl+R) in the top bar. Video, detections, sensor values and events are saved together on one clock."
                }
            }
            Label2 { visible: page.r.loaded; text: "Notes (saved with the session)" }
            Field { id: notes; visible: page.r.loaded; Layout.fillWidth: true; text: page.r.notes || ""; placeholderText: "e.g. tape check at 50 cm, lab lights on"
                    onEditingFinished: page.ctl.setNotes(text) }
        }

        // ---- editor ----
        Rectangle {
            Layout.fillWidth: true; Layout.fillHeight: true
            color: Theme.surface; border.width: 1; border.color: Theme.line; radius: Theme.radius
            EmptyState {
                anchors.fill: parent
                visible: !page.r.loaded
                icon: "play"
                title: "Pick a session to replay"
                body: "Video, boxes and plots follow one timeline. Left / Right step one frame, P plays."
            }
            ColumnLayout {
                visible: !!page.r.loaded
                anchors.fill: parent; anchors.margins: 12
                spacing: 8
                RowLayout {
                    spacing: 12
                    Text { text: page.r.name || ""; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tLabel + 2; elide: Text.ElideMiddle; Layout.maximumWidth: 360 }
                    Mark { label: page.r.simulated ? "REPLAY / SIMULATED" : "REPLAY" }
                    Item { Layout.fillWidth: true }
                    Text { text: page.r.busy ? "Exporting " + page.r.busy + "..." : ""; color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tCaption }
                    Btn { compact: true; iconName: "export"; text: "MP4"; enabled: !page.r.busy; hint: "Video with boxes and state"; onClicked: page.ctl.exportMp4() }
                    Btn { compact: true; iconName: "export"; text: "CSV"; enabled: !page.r.busy; hint: "Decisions with the sensor values at each decision"; onClicked: page.ctl.exportCsv() }
                    Btn { compact: true; iconName: "export"; text: "PDF"; enabled: !page.r.busy; hint: "One-page session report"; onClicked: page.ctl.exportPdf() }
                    Btn { compact: true; kind: "quiet"; iconName: "folder"; hint: "Open the session folder"; onClicked: page.ctl.openFolder() }
                }
                Item {
                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredHeight: 3
                    Rectangle { anchors.fill: parent; color: "#000000" }
                    VideoItem { anchors.fill: parent; anchors.margins: 16; feed: "replay"
                        colors: ({"bg": "#000000", "text": "#E7E9EB", "text2": "#A3ACB4", "hazard": Theme.hazardBox, "coco": "#E7E9EB", "line": Theme.line}) }
                    Bezel { anchors.fill: parent; state: page.r.state === "-" ? "STOP" : (page.r.state || "STOP"); opacity: page.r.state === "-" ? 0 : 1 }
                }
                PlotDesk {
                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredHeight: 2
                    source: "replay"
                    only: [0, 3, 4]
                    // short sessions: show the whole session; long ones: 20 s around the cursor
                    windowS: Math.max(2, Math.min(20, (page.r.dur || 20) + 0.5))
                    paused: true
                    tEnd: (page.r.dur || 20) <= 20 ? (page.r.t0Abs || 0) + windowS - 0.25 : (page.r.tAbs || 0) + 10
                    cursorT: page.r.tAbs || 0
                    tick: Math.round((page.r.tAbs || 0) * 1000)
                }
                // ---- the one timeline ----
                Item {
                    Layout.fillWidth: true; Layout.preferredHeight: 40
                    Item {
                        id: tl
                        anchors.fill: parent
                        anchors.leftMargin: scrub.leftPadding + 10; anchors.rightMargin: scrub.rightPadding + 10
                        clip: true                 // decisions that arrive after the last frame stay inside the bar
                        Repeater {
                            model: page.r.decisions || []
                            Rectangle {
                                x: modelData.t / Math.max(0.001, page.r.dur) * tl.width
                                width: Math.max(1, tl.width / Math.max(1, (page.r.decisions || []).length))
                                height: modelData.s === "STOP" ? 16 : (modelData.s === "WARNING" ? 10 : 3)
                                anchors.bottom: parent.bottom; anchors.bottomMargin: 4
                                color: Theme.stateColor(modelData.s)
                                opacity: 0.8
                            }
                        }
                        Repeater {
                            model: page.r.events || []
                            Rectangle { x: modelData.t / Math.max(0.001, page.r.dur) * tl.width; width: 1; height: tl.height; color: Theme.text3
                                ToolTip.visible: evm.containsMouse; ToolTip.text: modelData.text
                                MouseArea { id: evm; anchors.fill: parent; anchors.margins: -3; hoverEnabled: true } }
                        }
                    }
                    Slider2 {
                        id: scrub
                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                        from: 0; to: Math.max(0.001, page.r.dur || 0)
                        value: page.r.t || 0
                        onMoved: page.ctl.seek((page.r.t0 || 0) + value)
                        Accessible.name: "Timeline"
                    }
                }
                RowLayout {
                    spacing: 8
                    Btn { compact: true; iconName: page.r.playing ? "pause" : "play"; text: page.r.playing ? "Pause" : "Play"; onClicked: page.r.playing ? page.ctl.pause() : page.ctl.play() }
                    Btn { compact: true; text: "-1 frame"; onClicked: page.ctl.stepFrame(-1) }
                    Btn { compact: true; text: "+1 frame"; onClicked: page.ctl.stepFrame(1) }
                    Text { text: page.fmtT(page.r.t) + " / " + page.fmtT(page.r.dur); color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                    Text { text: "frame " + ((page.r.index !== undefined ? page.r.index + 1 : 0)) + " of " + page.r.nFrames + "  (camera #" + page.r.frame + ")" + (page.r.frameT !== null && page.r.frameT !== undefined ? "  (received " + page.fmtT(page.r.frameT) + ")" : ""); color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tCaption }
                    Item { Layout.fillWidth: true }
                    StateGlyph { visible: !!page.r.state && page.r.state !== "-"; state: (page.r.state && page.r.state !== "-") ? page.r.state : "STOP"; size: 16 }
                    Text { text: page.r.state || "-"; color: page.r.state === "-" ? Theme.text3 : Theme.stateColor(page.r.state); font.family: Theme.fLabel; font.pixelSize: Theme.tLabel; font.bold: true }
                }
            }
        }
    }
}
