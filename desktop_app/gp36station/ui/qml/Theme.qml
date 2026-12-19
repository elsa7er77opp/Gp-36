pragma Singleton
import QtQuick

// Single home of the design tokens (DESIGN.md section 2). Colour has a job: neutral UI, one accent for
// interaction, state colours only for state, red only for STOP.
QtObject {
    property bool dark: true
    property bool reduceMotion: false
    property bool present: false          // presentation mode: bigger state, readable from 2 m

    readonly property color bg:      dark ? "#0E1012" : "#F3F2EE"
    readonly property color surface: dark ? "#15181B" : "#FFFFFF"
    readonly property color raised:  dark ? "#1C2024" : "#FAF9F6"
    readonly property color line:    dark ? "#2A3036" : "#D8D6D0"
    readonly property color lineStrong: dark ? "#3A424A" : "#B9B6AE"
    readonly property color text:    dark ? "#E7E9EB" : "#17191B"
    readonly property color text2:   dark ? "#A3ACB4" : "#50565C"
    readonly property color text3:   dark ? "#87919A" : "#62686E"
    readonly property color accent:  dark ? "#7FB2FF" : "#1F5FBF"
    readonly property color onAccent: dark ? "#0E1012" : "#FFFFFF"
    readonly property color safe:    dark ? "#3DB57F" : "#1D7A4F"
    readonly property color warn:    dark ? "#E3A82B" : "#8F6200"
    readonly property color stop:    dark ? "#F0484E" : "#C3262B"
    readonly property color onState: dark ? "#0E1012" : "#FFFFFF"
    readonly property color hazardBox: dark ? "#B99CFF" : "#6B3FC4"
    readonly property color objectBox: dark ? "#E7E9EB" : "#17191B"
    readonly property var series: dark ? ["#E7E9EB", "#B99CFF", "#7CC4D8"] : ["#17191B", "#6B3FC4", "#1F7C93"]

    readonly property string fLabel: "Bahnschrift"
    readonly property string fBody: "Segoe UI Variable Text"
    readonly property string fNum: "Cascadia Mono"

    // type scale (px at 100 %)
    readonly property int tCaption: 12
    readonly property int tBody: 14
    readonly property int tLabel: 15
    readonly property int tValue: 20
    readonly property int tSection: 26
    readonly property int tState: present ? 96 : 56

    readonly property int u: 8              // grid
    readonly property int radius: 2
    readonly property int dur: reduceMotion ? 0 : 120

    function stateColor(s) { return s === "SAFE" ? safe : (s === "WARNING" ? warn : stop) }
    function plotColors() { return {"text": text, "text2": text2, "line": line, "accent": accent, "surface": surface} }
}
