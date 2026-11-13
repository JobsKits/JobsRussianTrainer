"""Jobs · 多语种拼读表。"""

# JOBS_TERMINAL_STYLE_GUARD_V1_BEGIN
# 保存与恢复由监督进程负责；导入本模块时不接管终端。
def _jobs_terminal_style_bootstrap_v1():
    import os as _os
    import base64 as _base64
    import json as _json
    import shutil as _shutil
    import subprocess as _subprocess
    import sys as _sys
    import tempfile as _tempfile

    _entry = _os.path.abspath(__file__)
    if _os.environ.get("JOBS_TERMINAL_STYLE_REEXEC") == _entry:
        _os.environ.pop("JOBS_TERMINAL_STYLE_REEXEC", None)
        return
    if (getattr(_sys, "frozen", False) or not _sys.stdin or not _sys.stdout
            or not _sys.stdin.isatty() or not _sys.stdout.isatty()
            or "NO_COLOR" in _os.environ
            or _os.environ.get("PLAIN_OUTPUT") == "1"
            or _os.environ.get("IS_SOURCETREE_RUNTIME") == "1"
            or any(_key.upper().startswith(("SOURCETREE", "SOURCE_TREE"))
                   for _key in _os.environ)):
        return
    if _os.name != "nt" and (_os.environ.get("TERM", "") in ("", "dumb")
                             or _os.environ.get("TMUX") or _os.environ.get("STY")):
        return
    _original = getattr(_sys, "orig_argv", None)
    _module_start = False
    for _argument in list(_original[1:]) if _original else []:
        if _argument == "--" or _os.path.abspath(_argument) == _entry:
            break
        if _argument in ("-c", "-m"):
            _module_start = True
            break
    if _module_start:
        _os.environ.update(NO_COLOR="1", PLAIN_OUTPUT="1", FORCE_COLOR="0", CLICOLOR="0")
        return
    _command = [_sys.executable] + (list(_original[1:]) if _original else list(_sys.argv))
    _environment = _os.environ.copy()
    _environment["JOBS_TERMINAL_STYLE_REEXEC"] = _entry
    _shell_core = r"""# 临时保护当前终端配色，业务进程自行管理原有退出清理。
jobs_terminal_style_run() {
    # 无法可靠保存原色时，沿用脚本已有的纯文本约定。
    jobs_terminal_style_plain() {
        PLAIN_OUTPUT=1
        NO_COLOR=1
        FORCE_COLOR=0
        CLICOLOR=0
        ANSI_COLORS_DISABLED=1
        npm_config_color=false
        export PLAIN_OUTPUT NO_COLOR FORCE_COLOR CLICOLOR ANSI_COLORS_DISABLED npm_config_color
        if "$@"; then
            jobs_style_exit_status=0
        else
            jobs_style_exit_status=$?
        fi
        exit "$jobs_style_exit_status"
    }
    if [ ! -t 0 ] || [ ! -t 1 ] || [ -z "${TERM:-}" ] ||
       [ "${TERM:-}" = dumb ] || [ "${NO_COLOR+x}" = x ] ||
       [ "${PLAIN_OUTPUT:-0}" = 1 ] || [ "${IS_SOURCETREE_RUNTIME:-0}" = 1 ] ||
       env | LC_ALL=C grep -qiE '^(SOURCETREE|SOURCE_TREE)'; then
        if "$@"; then
            jobs_style_exit_status=0
        else
            jobs_style_exit_status=$?
        fi
        exit "$jobs_style_exit_status"
    fi
    if [ -n "${TMUX:-}${STY:-}" ]; then
        jobs_terminal_style_plain "$@"
    fi
    jobs_style_tty=$(tty 2>/dev/null) || jobs_terminal_style_plain "$@"
    if ! ps -o pgid= -o tpgid= -p "$$" 2>/dev/null |
         LC_ALL=C awk 'NF == 2 && $1 == $2 && $1 > 0 { foreground = 1 } END { exit !foreground }'; then
        jobs_terminal_style_plain "$@"
    fi
    case ${JOBS_TERMINAL_STYLE_OWNER:-} in
        ''|*[!0-9]*) ;;
        *)
            if [ "${JOBS_TERMINAL_STYLE_TTY:-}" = "$jobs_style_tty" ] &&
               kill -0 "$JOBS_TERMINAL_STYLE_OWNER" 2>/dev/null; then
                if "$@"; then
                    jobs_style_exit_status=0
                else
                    jobs_style_exit_status=$?
                fi
                exit "$jobs_style_exit_status"
            fi
            ;;
    esac
    jobs_style_stty=$(stty -g 2>/dev/null < /dev/tty) || jobs_terminal_style_plain "$@"
    jobs_style_saved=''
    jobs_style_saved_rows=''
    jobs_style_applied_rows=''
    jobs_style_changed=0
    jobs_style_applied_complete=0
    jobs_style_query_active=0
    jobs_style_recovery=''
    jobs_style_exit_status=0
    jobs_style_esc=$(printf '\033')
    jobs_style_bel=$(printf '\007')
    # 只接受本次请求对应的 RGB 响应；非协议输入使本次探测失败。
    jobs_terminal_style_query() {
        jobs_style_query_key=$1
        printf '\033]%s;?\007' "$jobs_style_query_key" > /dev/tty || return 1
        jobs_style_reply=''
        for jobs_style_attempt in 1 2 3; do
            jobs_style_piece=$(dd bs=256 count=1 2>/dev/null < /dev/tty)
            jobs_style_reply=$jobs_style_reply$jobs_style_piece
            case $jobs_style_reply in
                *"$jobs_style_bel"|*"$jobs_style_esc\\") break ;;
                '') ;;
                "$jobs_style_esc"*) ;;
                *) break ;;
            esac
        done
        case $jobs_style_reply in
            "$jobs_style_esc]$jobs_style_query_key;rgb:"*"$jobs_style_bel")
                jobs_style_rgb=${jobs_style_reply#"$jobs_style_esc]$jobs_style_query_key;rgb:"}
                jobs_style_rgb=${jobs_style_rgb%"$jobs_style_bel"}
                ;;
            "$jobs_style_esc]$jobs_style_query_key;rgb:"*"$jobs_style_esc\\")
                jobs_style_rgb=${jobs_style_reply#"$jobs_style_esc]$jobs_style_query_key;rgb:"}
                jobs_style_rgb=${jobs_style_rgb%"$jobs_style_esc\\"}
                ;;
            *) return 1 ;;
        esac
        jobs_style_normalized=$(printf '%s\n' "$jobs_style_rgb" | LC_ALL=C awk -F/ '
            NF != 3 { exit 1 }
            {
                for (i = 1; i <= 3; i++) {
                    h = tolower($i)
                    if (length(h) < 1 || length(h) > 4 || h ~ /[^0-9a-f]/) exit 1
                    n = 0
                    for (j = 1; j <= length(h); j++) n = n * 16 + index("0123456789abcdef", substr(h, j, 1)) - 1
                    value[i] = int(n * 65535 / (16 ^ length(h) - 1) + 0.5)
                }
                printf "%d/%d/%d", value[1], value[2], value[3]
            }
        ') || return 1
        [ -n "$jobs_style_normalized" ]
    }
    # 查询可用不代表终端允许改色，按目标值核对实际生效结果。
    jobs_terminal_style_accepts_target() {
        jobs_style_requested_hex=''
        case $1 in
            10|12) jobs_style_requested_hex=ffffff ;;
            11) jobs_style_requested_hex=000000 ;;
            '4;'*)
                jobs_style_requested_index=0
                for jobs_style_requested_color in 000000 ff5f56 5fd787 ffd75f 5fafff d787ff 5fd7ff eeeeee 9e9e9e ff8787 87ffaf ffff87 87bfff ffafff afffff ffffff; do
                    if [ "4;$jobs_style_requested_index" = "$1" ]; then
                        jobs_style_requested_hex=$jobs_style_requested_color
                        break
                    fi
                    jobs_style_requested_index=$((jobs_style_requested_index + 1))
                done
                ;;
        esac
        [ -n "$jobs_style_requested_hex" ] || return 1
        printf '%s|%s\n' "$jobs_style_normalized" "$jobs_style_requested_hex" | LC_ALL=C awk -F'|' '
            function hexbyte(h) {
                return (index("0123456789abcdef", substr(h, 1, 1)) - 1) * 16 + index("0123456789abcdef", substr(h, 2, 1)) - 1
            }
            {
                if (split($1, actual, "/") != 3 || length($2) != 6) exit 1
                for (i = 1; i <= 3; i++) {
                    difference = actual[i] - hexbyte(substr($2, i * 2 - 1, 2)) * 257
                    if (difference < -255 || difference > 255) exit 1
                }
            }
        '
    }
    # 检测到后续改色时只恢复仍由本次保护持有的项，保留独立恢复入口。
    jobs_terminal_style_cleanup() {
        jobs_style_result=$1
        trap '' HUP INT TERM
        if [ "$jobs_style_query_active" = 1 ]; then
            stty "$jobs_style_stty" 2>/dev/null < /dev/tty || :
            jobs_style_query_active=0
        fi
        if [ "$jobs_style_changed" = 1 ]; then
            jobs_style_cleanup_ok=0
            jobs_style_conflicts=''
            jobs_style_restore_safe=''
            if [ "$jobs_style_applied_complete" = 1 ]; then
                jobs_style_stty=$(stty -g 2>/dev/null < /dev/tty) || jobs_style_stty=''
                if [ -n "$jobs_style_stty" ] && stty -echo -icanon min 0 time 1 2>/dev/null < /dev/tty; then
                    jobs_style_query_active=1
                    jobs_style_cleanup_ok=1
                    while IFS='|' read -r jobs_style_key jobs_style_expected jobs_style_original; do
                        [ -n "$jobs_style_key" ] || continue
                        if ! jobs_terminal_style_query "$jobs_style_key"; then
                            jobs_style_cleanup_ok=0
                            break
                        fi
                        if [ "$jobs_style_normalized" = "$jobs_style_expected" ]; then
                            jobs_style_restore_safe=$jobs_style_restore_safe$jobs_style_original
                        else
                            jobs_style_conflicts="$jobs_style_conflicts $jobs_style_key"
                        fi
                    done <<JOBS_STYLE_APPLIED
$jobs_style_applied_rows
JOBS_STYLE_APPLIED
                    stty "$jobs_style_stty" 2>/dev/null < /dev/tty || jobs_style_cleanup_ok=0
                    jobs_style_query_active=0
                fi
            fi
            if [ "$jobs_style_cleanup_ok" = 1 ] && printf '%s\033[0m' "$jobs_style_restore_safe" > /dev/tty; then
                if [ -z "$jobs_style_conflicts" ]; then
                    rm -f "$jobs_style_recovery"
                    rmdir "${jobs_style_recovery%/*}" 2>/dev/null || :
                else
                    printf '检测到运行期间的配色变更，已保留这些项：%s\n' "$jobs_style_conflicts" >&2
                    printf '确认要覆盖后续改色时才使用恢复入口：sh "%s"\n' "$jobs_style_recovery" >&2
                    [ "$jobs_style_result" -ne 0 ] || jobs_style_result=1
                fi
            else
                printf '终端配色未能安全自动恢复；确认覆盖当前配色后可运行：sh "%s"\n' "$jobs_style_recovery" >&2
                [ "$jobs_style_result" -ne 0 ] || jobs_style_result=1
            fi
        fi
        if [ "${2:-}" = continue ]; then
            jobs_style_cleanup_status=$jobs_style_result
            return 0
        fi
        exit "$jobs_style_result"
    }
    trap 'jobs_terminal_style_cleanup "$jobs_style_exit_status"' 0
    trap 'jobs_style_exit_status=129; exit 129' HUP
    trap 'jobs_style_exit_status=130; exit 130' INT
    trap 'jobs_style_exit_status=143; exit 143' TERM
    if ! stty -echo -icanon min 0 time 1 2>/dev/null < /dev/tty; then
        jobs_terminal_style_plain "$@"
    fi
    jobs_style_query_active=1
    jobs_style_probe_ok=1
    for jobs_style_key in 10 11 12 '4;0' '4;1' '4;2' '4;3' '4;4' '4;5' '4;6' '4;7' '4;8' '4;9' '4;10' '4;11' '4;12' '4;13' '4;14' '4;15'; do
        if ! jobs_terminal_style_query "$jobs_style_key"; then
            jobs_style_probe_ok=0
            break
        fi
        jobs_style_saved=$jobs_style_saved$jobs_style_reply
        jobs_style_saved_rows="$jobs_style_saved_rows$jobs_style_key|$jobs_style_reply
"
    done
    stty "$jobs_style_stty" 2>/dev/null < /dev/tty || { jobs_style_exit_status=1; exit 1; }
    jobs_style_query_active=0
    if [ "$jobs_style_probe_ok" != 1 ]; then
        printf '%s\n' '终端不支持完整配色保存，或启动时收到其它输入；保留原配色并使用纯文本。' >&2
        jobs_terminal_style_plain "$@"
    fi
    jobs_style_recovery_dir=$(umask 077; mktemp -d "${TMPDIR:-/tmp}/jobs-terminal-style.XXXXXX") || jobs_terminal_style_plain "$@"
    jobs_style_recovery=$jobs_style_recovery_dir/restore.sh
    if ! (umask 077; {
        printf '#!/bin/sh\n'
        printf '[ -t 0 ] && [ "$(tty)" = '\''%s'\'' ] || { printf '\''请在原终端运行恢复入口。\\n'\'' >&2; exit 1; }\n' "$jobs_style_tty"
        printf 'printf '\''本操作会覆盖此终端当前配色。确认恢复脚本启动前的配色，请输入 YES：'\'' >&2\n'
        printf 'IFS= read -r jobs_restore_choice\n[ "$jobs_restore_choice" = YES ] || exit 1\n'
        printf 'printf '\''%%s\\033[0m'\'' '\''%s'\'' > /dev/tty\n' "$jobs_style_saved"
    } > "$jobs_style_recovery"); then
        printf '%s\n' '无法保存终端配色恢复入口；保留原配色并使用纯文本。' >&2
        jobs_terminal_style_plain "$@"
    fi
    printf '正在准备本次终端临时配色；强退后恢复入口：sh "%s"\n' "$jobs_style_recovery" >&2
    jobs_style_changed=1
    printf '\033]10;#ffffff\007\033]11;#000000\007\033]12;#ffffff\007' > /dev/tty
    jobs_style_index=0
    for jobs_style_color in 000000 ff5f56 5fd787 ffd75f 5fafff d787ff 5fd7ff eeeeee 9e9e9e ff8787 87ffaf ffff87 87bfff ffafff afffff ffffff; do
        printf '\033]4;%s;#%s\007' "$jobs_style_index" "$jobs_style_color" > /dev/tty
        jobs_style_index=$((jobs_style_index + 1))
    done
    printf '\033[0m' > /dev/tty
    jobs_style_stty=$(stty -g 2>/dev/null < /dev/tty) || { jobs_style_exit_status=1; exit 1; }
    stty -echo -icanon min 0 time 1 2>/dev/null < /dev/tty || { jobs_style_exit_status=1; exit 1; }
    jobs_style_query_active=1
    jobs_style_probe_ok=1
    jobs_style_targets_ok=1
    while IFS='|' read -r jobs_style_key jobs_style_original; do
        [ -n "$jobs_style_key" ] || continue
        if ! jobs_terminal_style_query "$jobs_style_key"; then
            jobs_style_probe_ok=0
            break
        fi
        jobs_style_applied_rows="$jobs_style_applied_rows$jobs_style_key|$jobs_style_normalized|$jobs_style_original
"
        if ! jobs_terminal_style_accepts_target "$jobs_style_key"; then
            jobs_style_targets_ok=0
        fi
    done <<JOBS_STYLE_ORIGINAL
$jobs_style_saved_rows
JOBS_STYLE_ORIGINAL
    stty "$jobs_style_stty" 2>/dev/null < /dev/tty || { jobs_style_exit_status=1; exit 1; }
    jobs_style_query_active=0
    if [ "$jobs_style_probe_ok" != 1 ]; then
        printf '%s\n' '无法核实本次临时配色，已停止启动业务。' >&2
        jobs_style_exit_status=1
        exit 1
    fi
    jobs_style_applied_complete=1
    if [ "$jobs_style_targets_ok" != 1 ]; then
        jobs_terminal_style_cleanup 0 continue
        jobs_style_changed=0
        if [ "$jobs_style_cleanup_status" != 0 ]; then
            jobs_style_exit_status=1
            exit 1
        fi
        trap 'jobs_style_exit_status=129; exit 129' HUP
        trap 'jobs_style_exit_status=130; exit 130' INT
        trap 'jobs_style_exit_status=143; exit 143' TERM
        printf '%s\n' '终端未接受本次配色，已恢复原配色并使用纯文本。' >&2
        jobs_terminal_style_plain "$@"
    fi
    printf '%s\n' '本次终端已临时使用黑底白字。' >&2
    JOBS_TERMINAL_STYLE_TTY=$jobs_style_tty
    JOBS_TERMINAL_STYLE_OWNER=$$
    export JOBS_TERMINAL_STYLE_TTY JOBS_TERMINAL_STYLE_OWNER
    if "$@"; then
        jobs_style_exit_status=0
    else
        jobs_style_exit_status=$?
    fi
    exit "$jobs_style_exit_status"
}
"""
    _powershell_core = r"""$__jobsTerminalCommand = @($args)
# BEGIN JOBS_TERMINAL_STYLE_V1 - session-only colors; no profile or registry changes.
function New-JobsTerminalStyleState {
    if ($PSVersionTable.PSVersion.Major -lt 5) { return @{ JobsTerminalPlainFallback = $true; Before = @{} } }
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT -or $Host.Name -ne 'ConsoleHost') { return $null }
    if ([Console]::IsInputRedirected -or [Console]::IsOutputRedirected -or [Console]::IsErrorRedirected) { return $null }
    if ((Test-Path Env:NO_COLOR) -or $env:TERM -ieq 'dumb' -or $env:PLAIN_OUTPUT -eq '1') { return $null }
    foreach ($key in [Environment]::GetEnvironmentVariables().Keys) {
        if ([string]$key -match '^(?i:SOURCE_?TREE)') { return $null }
    }
    if (-not ('Jobs.TerminalStyleV1.Native' -as [type])) {
        try {
        Add-Type -ErrorAction Stop -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
namespace Jobs.TerminalStyleV1 {
    public static class Native {
        [StructLayout(LayoutKind.Explicit, Size=20, CharSet=CharSet.Unicode)]
        public struct InputRecord {
            [FieldOffset(0)] public ushort Kind;
            [FieldOffset(4)] public int Down;
            [FieldOffset(8)] public ushort Repeat;
            [FieldOffset(10)] public ushort Key;
            [FieldOffset(12)] public ushort Scan;
            [FieldOffset(14)] public char Character;
            [FieldOffset(16)] public uint Modifiers;
        }
        [DllImport("kernel32.dll")] static extern IntPtr GetStdHandle(int n);
        [DllImport("kernel32.dll")] static extern IntPtr GetConsoleWindow();
        [DllImport("kernel32.dll")] static extern bool GetConsoleMode(IntPtr h, out uint mode);
        [DllImport("kernel32.dll")] static extern bool SetConsoleMode(IntPtr h, uint mode);
        [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint milliseconds);
        [DllImport("kernel32.dll")] static extern bool GetNumberOfConsoleInputEvents(IntPtr h, out uint count);
        [DllImport("kernel32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)] static extern bool ReadConsoleInputW(IntPtr h, [Out] InputRecord[] records, uint count, out uint read);
        [DllImport("kernel32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)] static extern bool WriteConsoleInputW(IntPtr h, InputRecord[] records, uint count, out uint written);
        const string OwnerName = "JOBS_TERMINAL_STYLE_WINDOWS_OWNER";
        static readonly string[] Keys = { "10", "11", "4;0", "4;1", "4;2", "4;3", "4;4", "4;5", "4;6", "4;7", "4;8", "4;9", "4;10", "4;11", "4;12", "4;13", "4;14", "4;15" };
        static readonly string[] Hex = { "000000", "ff5f56", "5fd787", "ffd75f", "5fafff", "d787ff", "5fd7ff", "eeeeee", "9e9e9e", "ff8787", "87ffaf", "ffff87", "87bfff", "ffafff", "afffff", "ffffff" };
        static readonly Regex Reply = new Regex("\\x1b\\](?<key>10|11|4;[0-9]{1,2});(?<rgb>rgb:[0-9a-f]{1,4}/[0-9a-f]{1,4}/[0-9a-f]{1,4})(?:\\x07|\\x1b\\\\)", RegexOptions.IgnoreCase);
        public sealed class State {
            public IntPtr Input, Output;
            public uint OutputMode;
            public ConsoleColor Foreground, Background;
            public Dictionary<string,string> Original, Applied;
            public string Owner, PreviousOwner, Recovery;
            public bool Active, ModeChanged, Fallback;
            public Dictionary<string,string> EnvironmentBefore = new Dictionary<string,string>();
        }
        static string Escape(string key, string value) { return "\x1b]" + key + ";" + value + "\x07"; }
        static string Rgb(string hex) { return "rgb:" + hex.Substring(0,2) + "/" + hex.Substring(2,2) + "/" + hex.Substring(4,2); }
        static string Normal(string rgb) {
            string[] parts = rgb.Substring(4).Split('/');
            for (int n=0; n<3; n++) {
                int maximum = (1 << (4 * parts[n].Length)) - 1;
                int value = Convert.ToInt32(parts[n],16);
                parts[n] = ((value * 65535L + maximum/2) / maximum).ToString("x4");
            }
            return String.Join("/",parts);
        }
        // Preserve unrelated key/window records instead of consuming user input during color queries.
        static Dictionary<string,string> Query(State state) {
            uint pending;
            if (!GetNumberOfConsoleInputEvents(state.Input,out pending) || pending != 0) { return null; }
            StringBuilder commands = new StringBuilder();
            foreach (string key in Keys) { commands.Append(Escape(key,"?")); }
            Console.Write(commands.ToString());
            List<InputRecord> records = new List<InputRecord>();
            List<int> characterIndices = new List<int>();
            StringBuilder text = new StringBuilder();
            Dictionary<string,string> result = new Dictionary<string,string>();
            Stopwatch timer = Stopwatch.StartNew();
            try {
                while (timer.ElapsedMilliseconds < 600) {
                    if (result.Count == Keys.Length && GetNumberOfConsoleInputEvents(state.Input,out pending) && pending == 0) { break; }
                    if (WaitForSingleObject(state.Input,20) != 0) { continue; }
                    InputRecord[] item = new InputRecord[1]; uint read;
                    if (!ReadConsoleInputW(state.Input,item,1,out read) || read != 1) { break; }
                    int index = -1;
                    if (item[0].Kind == 1 && item[0].Character != '\0') {
                        if (item[0].Down != 0) { index = text.Length; text.Append(item[0].Character); }
                        else if (text.Length != 0 && text[text.Length-1] == item[0].Character) { index = text.Length-1; }
                    }
                    records.Add(item[0]); characterIndices.Add(index);
                    foreach (Match match in Reply.Matches(text.ToString())) {
                        string key = match.Groups["key"].Value;
                        if (Array.IndexOf(Keys,key) >= 0) { result[key] = match.Groups["rgb"].Value; }
                    }
                }
            } finally {
                bool[] used = new bool[text.Length];
                foreach (Match match in Reply.Matches(text.ToString())) {
                    for (int n=match.Index; n<match.Index+match.Length; n++) { used[n] = true; }
                }
                List<InputRecord> replay = new List<InputRecord>();
                for (int n=0; n<records.Count; n++) {
                    int index = characterIndices[n];
                    if (index < 0 || !used[index]) { replay.Add(records[n]); }
                }
                if (replay.Count != 0) {
                    uint written;
                    if (!WriteConsoleInputW(state.Input,replay.ToArray(),(uint)replay.Count,out written) || written != replay.Count) {
                        Console.Error.WriteLine("[Jobs] Could not replay terminal input; color protection is unavailable.");
                        result.Clear();
                    }
                }
            }
            return result.Count == Keys.Length ? result : null;
        }
        static void Plain(State state) {
            foreach (string key in new string[] { "NO_COLOR", "PLAIN_OUTPUT", "FORCE_COLOR", "CLICOLOR", "ANSI_COLORS_DISABLED" }) {
                state.EnvironmentBefore[key] = Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key, key == "FORCE_COLOR" || key == "CLICOLOR" ? "0" : "1");
            }
            state.Fallback = true;
        }
        public static void Enter(State state) {
            try {
                state.Input = GetStdHandle(-10); state.Output = GetStdHandle(-11);
                uint inputMode;
                if (!GetConsoleMode(state.Input,out inputMode) || !GetConsoleMode(state.Output,out state.OutputMode)) { Plain(state); return; }
                IntPtr window = GetConsoleWindow();
                if (window == IntPtr.Zero) { Plain(state); return; }
                string identity = window.ToInt64().ToString("x");
                state.PreviousOwner = Environment.GetEnvironmentVariable(OwnerName);
                if (!String.IsNullOrEmpty(state.PreviousOwner)) {
                    string[] owner = state.PreviousOwner.Split(':');
                    int pid; long started;
                    if (owner.Length == 3 && owner[0] == identity && Int32.TryParse(owner[1],out pid) && Int64.TryParse(owner[2],out started)) {
                        try { if (Process.GetProcessById(pid).StartTime.ToUniversalTime().Ticks == started) { return; } } catch {}
                    }
                }
                state.Foreground = Console.ForegroundColor; state.Background = Console.BackgroundColor;
                if ((state.OutputMode & 4) == 0) {
                    if (!SetConsoleMode(state.Output,state.OutputMode | 4)) { Plain(state); return; }
                    state.ModeChanged = true;
                }
                state.Original = Query(state);
                if (state.Original == null) { Restore(state); Plain(state); return; }
                state.Applied = new Dictionary<string,string>();
                state.Applied["10"] = "rgb:ff/ff/ff"; state.Applied["11"] = "rgb:00/00/00";
                for (int n=0; n<16; n++) { state.Applied["4;"+n] = Rgb(Hex[n]); }
                StringBuilder restore = new StringBuilder();
                foreach (string key in Keys) { restore.Append(Escape(key,state.Original[key])); }
                string encoded = Convert.ToBase64String(Encoding.UTF8.GetBytes(restore.ToString()));
                state.Recovery = Path.Combine(Path.GetTempPath(),"JobsTerminalStyle-"+Process.GetCurrentProcess().Id+"-"+Guid.NewGuid().ToString("N")+".ps1");
                string manual = "# Restore only the session colors saved by this Jobs script.\r\n"+
                    "if ([Console]::IsOutputRedirected) { throw 'Run in the original console.' }\r\n"+
                    "Add-Type -Namespace Jobs -Name RecoveryConsole -MemberDefinition '[System.Runtime.InteropServices.DllImport(\"kernel32.dll\")] public static extern System.IntPtr GetStdHandle(int n); [System.Runtime.InteropServices.DllImport(\"kernel32.dll\")] public static extern bool GetConsoleMode(System.IntPtr h, out uint m); [System.Runtime.InteropServices.DllImport(\"kernel32.dll\")] public static extern bool SetConsoleMode(System.IntPtr h, uint m);'\r\n"+
                    "$h = [Jobs.RecoveryConsole]::GetStdHandle(-11); [uint32]$m = 0\r\n"+
                    "if (-not [Jobs.RecoveryConsole]::GetConsoleMode($h, [ref]$m)) { throw 'Run in the original console.' }\r\n"+
                    "try {\r\nif (-not [Jobs.RecoveryConsole]::SetConsoleMode($h, ($m -bor 4))) { throw 'Cannot enable terminal recovery.' }\r\n"+
                    "[Console]::Write([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('"+encoded+"')))\r\n"+
                    "[Console]::ForegroundColor = [ConsoleColor]"+((int)state.Foreground)+"\r\n"+
                    "[Console]::BackgroundColor = [ConsoleColor]"+((int)state.Background)+"\r\n"+
                    "[Console]::Write([string][char]27 + '[39;49m')\r\n"+
                    "} finally { [void][Jobs.RecoveryConsole]::SetConsoleMode($h, $m) }\r\n";
                File.WriteAllText(state.Recovery,manual,new UTF8Encoding(false));
                state.Owner = identity+":"+Process.GetCurrentProcess().Id+":"+Process.GetCurrentProcess().StartTime.ToUniversalTime().Ticks;
                Environment.SetEnvironmentVariable(OwnerName,state.Owner);
                state.Active = true;
                foreach (string key in Keys) { Console.Write(Escape(key,state.Applied[key])); }
                Console.ForegroundColor = ConsoleColor.White; Console.BackgroundColor = ConsoleColor.Black;
                Dictionary<string,string> check = Query(state);
                foreach (string key in Keys) {
                    if (check == null || Normal(check[key]) != Normal(state.Applied[key])) { Restore(state); Plain(state); return; }
                }
            } catch (Exception error) {
                Restore(state); Plain(state);
                Console.Error.WriteLine("[Jobs] Terminal style unavailable: " + error.Message);
            }
        }
        public static void Restore(State state) {
            if (state == null) { return; }
            try {
                if (state.Active) {
                    Dictionary<string,string> current = Query(state);
                    bool complete = current != null;
                    if (current != null) {
                        bool restoreForeground = Console.ForegroundColor == ConsoleColor.White && Normal(current["10"]) == Normal(state.Applied["10"]) && Normal(current["4;15"]) == Normal(state.Applied["4;15"]);
                        bool restoreBackground = Console.BackgroundColor == ConsoleColor.Black && Normal(current["11"]) == Normal(state.Applied["11"]) && Normal(current["4;0"]) == Normal(state.Applied["4;0"]);
                        foreach (string key in Keys) {
                            if (Normal(current[key]) == Normal(state.Applied[key])) { Console.Write(Escape(key,state.Original[key])); }
                            else if (Normal(current[key]) != Normal(state.Original[key])) {
                                complete = false; Console.Error.WriteLine("[Jobs] Kept a concurrent color change: " + key);
                            }
                        }
                        if (restoreForeground) { Console.ForegroundColor = state.Foreground; Console.Write("\x1b[39m"); }
                        if (restoreBackground) { Console.BackgroundColor = state.Background; Console.Write("\x1b[49m"); }
                    }
                    if (complete) {
                        Dictionary<string,string> check = Query(state);
                        foreach (string key in Keys) { if (check == null || Normal(check[key]) != Normal(state.Original[key])) { complete = false; } }
                    }
                    if (complete) { File.Delete(state.Recovery); }
                    else { Console.Error.WriteLine("[Jobs] Color restore needs review. Manual recovery: powershell -NoProfile -File \""+state.Recovery+"\""); }
                }
            } catch (Exception error) {
                Console.Error.WriteLine("[Jobs] Color restore failed: "+error.Message+"; recovery: "+state.Recovery);
            } finally {
                if (state.Owner != null && Environment.GetEnvironmentVariable(OwnerName) == state.Owner) { Environment.SetEnvironmentVariable(OwnerName,state.PreviousOwner); }
                state.Active = false;
                uint currentMode;
                if (state.ModeChanged && GetConsoleMode(state.Output,out currentMode) && currentMode == (state.OutputMode | 4)) { SetConsoleMode(state.Output,state.OutputMode); }
                state.ModeChanged = false;
                if (state.Fallback) {
                    foreach (KeyValuePair<string,string> pair in state.EnvironmentBefore) {
                        string applied = pair.Key == "FORCE_COLOR" || pair.Key == "CLICOLOR" ? "0" : "1";
                        if (Environment.GetEnvironmentVariable(pair.Key) == applied) { Environment.SetEnvironmentVariable(pair.Key,pair.Value); }
                    }
                    state.Fallback = false;
                }
            }
        }
    }
}
'@
        } catch {
            [Console]::Error.WriteLine('[Jobs] Terminal style setup failed; using plain output: ' + $_.Exception.Message)
            return @{ JobsTerminalPlainFallback = $true; Before = @{} }
        }
    }
    return New-Object Jobs.TerminalStyleV1.Native+State
}
# Guard setup is optional; failure keeps business behavior and the user's original terminal settings.
function Start-JobsTerminalStyle {
    param($State)
    if ($State -is [Collections.IDictionary] -and $State.Contains('JobsTerminalPlainFallback')) {
        foreach ($key in @('NO_COLOR', 'PLAIN_OUTPUT', 'FORCE_COLOR', 'CLICOLOR', 'ANSI_COLORS_DISABLED')) {
            $State.Before[$key] = [Environment]::GetEnvironmentVariable($key)
            [Environment]::SetEnvironmentVariable($key, $(if (@('FORCE_COLOR', 'CLICOLOR') -contains $key) { '0' } else { '1' }))
        }
        return
    }
    if ($null -ne $State) { [Jobs.TerminalStyleV1.Native]::Enter($State) }
}
# A finally block also runs for script exit and Ctrl+C; direct .NET calls avoid stopped pipelines.
function Stop-JobsTerminalStyle {
    param($State)
    if ($State -is [Collections.IDictionary] -and $State.Contains('JobsTerminalPlainFallback')) {
        foreach ($key in $State.Before.Keys) {
            $applied = if (@('FORCE_COLOR', 'CLICOLOR') -contains $key) { '0' } else { '1' }
            if ([Environment]::GetEnvironmentVariable($key) -ceq $applied) { [Environment]::SetEnvironmentVariable($key, $State.Before[$key]) }
        }
        return
    }
    if ($null -ne $State) { [Jobs.TerminalStyleV1.Native]::Restore($State) }
}
# END JOBS_TERMINAL_STYLE_V1

$__jobsTerminalStyleState = $null
$__jobsTerminalExitCode = 0
try {
    $__jobsTerminalStyleState = New-JobsTerminalStyleState
    Start-JobsTerminalStyle $__jobsTerminalStyleState
    if ($null -eq $__jobsTerminalCommand -or $__jobsTerminalCommand.Count -eq 0) { throw 'A program is required.' }
    $__jobsTerminalProgram = $__jobsTerminalCommand[0]
    $__jobsTerminalArguments = @()
    if ($__jobsTerminalCommand.Count -gt 1) { $__jobsTerminalArguments = @($__jobsTerminalCommand[1..($__jobsTerminalCommand.Count-1)]) }
    $LASTEXITCODE = 0
    & $__jobsTerminalProgram @__jobsTerminalArguments
    $__jobsTerminalCommandSucceeded = $?
    $__jobsTerminalExitCode = $LASTEXITCODE
    if (-not $__jobsTerminalCommandSucceeded -and $__jobsTerminalExitCode -eq 0) { $__jobsTerminalExitCode = 1 }
} finally {
    Stop-JobsTerminalStyle $__jobsTerminalStyleState
}
exit $__jobsTerminalExitCode
"""
    _interrupted = False
    # 等监督进程完成恢复后再退出，避免 Ctrl+C 提前关闭控制终端。
    def _wait(_arguments):
        nonlocal _interrupted
        _process = _subprocess.Popen(_arguments, env=_environment)
        while True:
            try:
                return _process.wait()
            except KeyboardInterrupt:
                _interrupted = True
                continue
    try:
        if _os.name == "nt":
            _powershell = _shutil.which("powershell.exe") or _shutil.which("pwsh.exe")
            if not _powershell:
                _os.environ.update(NO_COLOR="1", PLAIN_OUTPUT="1", FORCE_COLOR="0", CLICOLOR="0")
                return
            with _tempfile.TemporaryDirectory(prefix="jobs-terminal-style-") as _directory:
                _wrapper = _os.path.join(_directory, "guard.ps1")
                with open(_wrapper, "w", encoding="utf-8-sig", newline="\n") as _file:
                    _file.write(_powershell_core)
                # 原参数经 JSON 交给原生 Python 数组，避开旧 Windows PowerShell 的参数重解析。
                _environment["JOBS_TERMINAL_STYLE_PYTHON_COMMAND"] = _json.dumps(_command, ensure_ascii=False)
                _receipt = _os.path.join(_directory, "started")
                _environment["JOBS_TERMINAL_STYLE_PYTHON_RECEIPT"] = _receipt
                _bridge_source = """import json, os, subprocess, sys
command = json.loads(os.environ.pop('JOBS_TERMINAL_STYLE_PYTHON_COMMAND'))
with open(os.environ.pop('JOBS_TERMINAL_STYLE_PYTHON_RECEIPT'), 'wb') as receipt:
    receipt.write(b'started')
process = subprocess.Popen(command)
while True:
    try:
        result = process.wait()
        break
    except KeyboardInterrupt:
        continue
sys.exit(result if result >= 0 else 128 - result)
"""
                _bridge = "exec(__import__('base64').b64decode('" + _base64.b64encode(_bridge_source.encode()).decode() + "'))"
                _result = _wait([_powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
                                 "-File", _wrapper, _sys.executable, "-c", _bridge])
                if not _os.path.exists(_receipt) and not _interrupted and _result not in (129, 130, 143, -1073741510, 0xC000013A):
                    _os.environ.update(NO_COLOR="1", PLAIN_OUTPUT="1", FORCE_COLOR="0", CLICOLOR="0")
                    print("终端配色保护未能启动，保持原配色并使用纯文本。", file=_sys.stderr)
                    return
        else:
            _result = _wait(["/bin/sh", "-c", _shell_core + '\njobs_terminal_style_run "$@"\n',
                             "jobs-terminal-style", *_command])
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except OSError:
        _os.environ.update(NO_COLOR="1", PLAIN_OUTPUT="1", FORCE_COLOR="0", CLICOLOR="0")
        print("终端配色保护未能启动，保持原配色并使用纯文本。", file=_sys.stderr)
        return
    if _result in (-1073741510, 0xC000013A):
        raise SystemExit(130)
    raise SystemExit(_result if _result >= 0 else 128 - _result)


if __name__ == "__main__":
    _jobs_terminal_style_bootstrap_v1()
# JOBS_TERMINAL_STYLE_GUARD_V1_END

import sys
import random
import re

from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QColor, QFont, QKeySequence, QShortcut, QPalette
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QSlider, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox,
)

from russian_trainer.data import (
    COURSES, HANGUL_CODAS, SOFT_VOWELS, VOWELS, CONSONANTS,
    RUSSIAN_COURSE, uncommon,
)
from russian_trainer.speech import Speaker, language_engine, russian_engine

STYLE = """
QWidget { color: #243651; }
QDialog { background: #f4f6fa; }
QTableCornerButton::section { background: #eaf0fa; border: none;
 border-right: 1px solid #dbe4f3; border-bottom: 1px solid #dbe4f3; }
QToolTip { background: white; color: #243651; border: 1px solid #d5deeb; }
QMainWindow, QWidget#root { background: #f4f6fa; color: #182944; }
QLabel { color: #243651; }
QLabel#title { font-size: 28px; font-weight: 700; }
QLabel#subtitle { color: #6b7890; font-size: 13px; }
QLabel#phonetic { color: #6b7890; font-size: 10px; }
QLabel#syllable { color: #215bce; font-size: 52px; font-weight: 700; }
QWidget#card { background: white; border-radius: 14px; }
QPushButton { background: white; color: #254164; border: 1px solid #d5deeb;
 border-radius: 7px; padding: 8px 14px; font-size: 13px; }
QPushButton:hover { background: #eaf1ff; border-color: #98b6ee; }
QPushButton:pressed { background: #cedeff; }
QPushButton#primary { background: #285fcb; color: white; border: none; }
QComboBox { background: white; color: #243651; border: 1px solid #d5deeb;
 border-radius: 6px; padding: 6px 10px; min-height: 22px; }
QComboBox QAbstractItemView { background: white; color: #243651; selection-background-color: #dce8ff; }
QTableWidget { background: white; color: #243651; border: 1px solid #dce4f0;
 gridline-color: #e7edf5; selection-background-color: #285fcb; selection-color: white; }
QHeaderView::section { background: #eaf0fa; color: #294e85;
 border: none; border-right: 1px solid #dbe4f3; border-bottom: 1px solid #dbe4f3;
 padding: 8px; font-size: 19px; font-weight: 600; }
QSlider::groove:horizontal { height: 5px; background: #d7e1f1; border-radius: 2px; }
QSlider::handle:horizontal { width: 15px; margin: -5px 0; background: #285fcb; border-radius: 7px; }
"""


DARK_COLORS = {
    "#f4f6fa": "#171e29", "#182944": "#e5edf8", "#243651": "#e5edf8",
    "#6b7890": "#a5b5cc", "#215bce": "#80b0ff", "white": "#263244",
    "#254164": "#dce8fa", "#d5deeb": "#46566e", "#eaf1ff": "#344761",
    "#98b6ee": "#80b0ff", "#cedeff": "#415d82", "#dce8ff": "#415d82",
    "#dce4f0": "#46566e", "#e7edf5": "#38485e", "#eaf0fa": "#2e3e55",
    "#294e85": "#b4d1ff", "#dbe4f3": "#46566e", "#d7e1f1": "#46566e",
}


class TrainerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("Jobs", "RussianTrainer")
        self.course = RUSSIAN_COURSE
        saved_course = self.settings.value("language", "ru")
        if saved_course in COURSES:
            self.course = COURSES[saved_course]
        self.current_coda = ""
        self.current_text = self.course.syllable(self.course.consonants[0], self.course.vowels[0]) or ""
        self.setWindowTitle(f"Jobs · {self.course.title}")
        self.resize(1120, 860)
        self.setMinimumSize(820, 600)
        engine_factory = russian_engine if self.course.key == "ru" else language_engine
        if self.course.key == "ru":
            self.engine, self.voices = engine_factory(self)
        else:
            self.engine, self.voices = engine_factory(self, self.course.locale)
        self.speaker = Speaker(self.engine, self, self.course.locale)
        self.root = QWidget(objectName="root")
        self.setCentralWidget(self.root)
        layout = QVBoxLayout(self.root)
        layout.setContentsMargins(26, 20, 26, 18)
        layout.setSpacing(12)
        titlebar = QHBoxLayout()
        self.title_label = QLabel(self.course.title, objectName="title")
        titlebar.addWidget(self.title_label)
        self.course_combo = QComboBox()
        for course in COURSES.values():
            self.course_combo.addItem(course.title, course.key)
        self.course_combo.setCurrentIndex(max(0, self.course_combo.findData(self.course.key)))
        self.course_combo.currentIndexChanged.connect(self.change_course)
        titlebar.addWidget(self.course_combo)
        titlebar.addStretch()
        self.theme_combo = QComboBox()
        self.theme_combo.setAccessibleName("界面主题")
        for label, mode in [("白天", "light"), ("黑夜", "dark"), ("跟随系统", "system")]:
            self.theme_combo.addItem(label, mode)
        saved_theme = self.settings.value("appearance/theme", "system")
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(saved_theme)))
        self.theme_combo.currentIndexChanged.connect(self.change_theme)
        titlebar.addWidget(self.theme_combo)
        self.help_button = QPushButton("语音帮助")
        self.help_button.clicked.connect(self.show_help)
        titlebar.addWidget(self.help_button)
        layout.addLayout(titlebar)
        self.subtitle = QLabel(objectName="subtitle")
        layout.addWidget(self.subtitle)

        self.card = QWidget(objectName="card")
        card_layout = QHBoxLayout(self.card)
        card_layout.setContentsMargins(22, 12, 22, 12)
        self.syllable = QLabel("ба", objectName="syllable")
        self.syllable.setMinimumWidth(105)
        card_layout.addWidget(self.syllable)
        details = QVBoxLayout()
        self.formula = QLabel("б + а")
        self.formula.setFont(QFont("", 15, QFont.Weight.Bold))
        self.transcription = QLabel()
        self.transcription.setFont(QFont("", 13))
        self.hint = QLabel(self.course.notice)
        self.hint.setWordWrap(True)
        details.addWidget(self.formula)
        details.addWidget(self.transcription)
        details.addWidget(self.hint)
        card_layout.addLayout(details, 1)
        layout.addWidget(self.card)

        controls = QHBoxLayout()
        self.voice_label = QLabel(f"{self.course.title}声音")
        controls.addWidget(self.voice_label)
        self.voice_combo = QComboBox()
        self.voice_combo.addItems(
            [voice.name() for voice in self.voices]
            or [f"未安装{self.course.title}声音"]
        )
        self.voice_combo.setEnabled(bool(self.voices))
        saved_voice = self.settings.value(self._setting_key("voice"), "")
        index = self.voice_combo.findText(saved_voice)
        if index >= 0:
            self.voice_combo.setCurrentIndex(index)
        self.voice_combo.currentIndexChanged.connect(self.change_voice)
        controls.addWidget(self.voice_combo)
        controls.addSpacing(14)
        self.coda_label = QLabel("收音")
        controls.addWidget(self.coda_label)
        self.coda_combo = QComboBox()
        for coda in HANGUL_CODAS:
            self.coda_combo.addItem("无收音" if not coda else coda, coda)
        self.coda_combo.setVisible(bool(self.course.codas))
        self.coda_label.setVisible(bool(self.course.codas))
        self.coda_combo.currentIndexChanged.connect(self.change_coda)
        controls.addWidget(self.coda_combo)
        controls.addSpacing(14)
        controls.addWidget(QLabel("语速"))
        self.rate_combo = QComboBox()
        for title, rate in [("慢速", -0.4), ("稍慢", -0.2), ("正常", 0.0)]:
            self.rate_combo.addItem(title, rate)
        self.rate_combo.setCurrentIndex(max(0, min(2, self.settings.value(self._setting_key("rate"), 1, type=int))))
        self.rate_combo.currentIndexChanged.connect(self.change_rate)
        controls.addWidget(self.rate_combo)
        controls.addWidget(QLabel("重复"))
        self.repeat_combo = QComboBox()
        self.repeat_combo.addItems(["1 次", "2 次", "3 次"])
        self.repeat_combo.setCurrentIndex(max(0, min(2, self.settings.value(self._setting_key("repeat"), 0, type=int))))
        controls.addWidget(self.repeat_combo)
        controls.addSpacing(14)
        controls.addWidget(QLabel("音量"))
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(max(0, min(100, self.settings.value(self._setting_key("volume"), 85, type=int))))
        self.volume.setMaximumWidth(110)
        self.volume.valueChanged.connect(self.change_volume)
        controls.addWidget(self.volume)
        controls.addStretch()
        layout.addLayout(controls)

        self.table = QTableWidget()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setMinimumSectionSize(48)
        self.table.horizontalHeader().setMinimumHeight(64)
        self.table.verticalHeader().setDefaultSectionSize(64)
        for header in (self.table.horizontalHeader(), self.table.verticalHeader()):
            header.setSectionsClickable(True)
            header.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
            header.setFont(QFont("", 26, QFont.Weight.Bold))
        self.table.horizontalHeader().sectionClicked.connect(lambda col: self.play_letter(self.course.vowels[col]))
        self.table.verticalHeader().sectionClicked.connect(lambda row: self.play_letter(self.course.consonants[row]))
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setFont(QFont("", 12))
        self.table.cellClicked.connect(self.play_cell)
        self.table.currentCellChanged.connect(self.selection_changed)
        layout.addWidget(self.table, 1)
        self.legend = QLabel(objectName="subtitle")
        layout.addWidget(self.legend)

        actions = QHBoxLayout()
        for text, callback, primary in [
            ("再听一次  Space", self.replay, True),
            ("整行连读", self.play_row, False),
            ("随机练习", self.play_random, False),
            ("停止  Esc", self.stop, False),
        ]:
            button = QPushButton(text)
            if primary:
                button.setObjectName("primary")
            button.clicked.connect(callback)
            actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)
        self.status = QLabel("准备好了 · 点击任一格子开始" if self.engine else f"未检测到{self.course.title}声音 · 请先查看「语音帮助」")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.shortcuts = []
        for key, callback in [("Space", self.replay), ("Return", self.replay), ("Escape", self.stop)]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)
        self._connect_speaker()
        self._update_course_labels()
        self._rebuild_table()
        self.table.setCurrentCell(0, 0)
        self.change_voice()
        self.change_rate()
        self.change_volume()
        self._changing_theme = False
        QApplication.instance().styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        self.change_theme()

    def _setting_key(self, name):
        return name if self.course.key == "ru" else f"{self.course.key}/{name}"

    def _connect_speaker(self):
        self.speaker.started.connect(self.on_started)
        self.speaker.finished.connect(lambda: self.status.setText("播放完成 · 可以跟读，或按空格重听"))
        self.speaker.failed.connect(self.on_error)

    def _save_course_settings(self):
        self.settings.setValue(self._setting_key("voice"), self.voice_combo.currentText())
        self.settings.setValue(self._setting_key("rate"), self.rate_combo.currentIndex())
        self.settings.setValue(self._setting_key("repeat"), self.repeat_combo.currentIndex())
        self.settings.setValue(self._setting_key("volume"), self.volume.value())

    def _update_course_labels(self):
        self.setWindowTitle(f"Jobs · {self.course.title}")
        self.title_label.setText(self.course.title)
        self.voice_label.setText(f"{self.course.title}声音")
        self.subtitle.setText(
            f"{self.course.locale}  /  点上方元音、左侧辅音 / 声母或中间组合即可朗读"
        )

    def _rebuild_table(self):
        self.table.setRowCount(len(self.course.consonants))
        self.table.setColumnCount(len(self.course.vowels))
        self.table.setHorizontalHeaderLabels([
            self.course.display_vowel(v) for v in self.course.vowels
        ])
        self.table.setVerticalHeaderLabels(self.course.consonants)
        for column, vowel in enumerate(self.course.vowels):
            self.table.horizontalHeaderItem(column).setToolTip(
                f"点击试听元音 {self.course.display_vowel(vowel)} · {self.course.pronunciation_hint_for_vowel(vowel)}"
            )
        for row, consonant in enumerate(self.course.consonants):
            self.table.verticalHeaderItem(row).setToolTip(f"点击朗读辅音字母或声母 {consonant}")
            for column, vowel in enumerate(self.course.vowels):
                syllable = self.course.syllable(consonant, vowel, self.current_coda)
                rare = self.course.is_rare(consonant) or (
                    self.course.key == "ru" and uncommon(consonant, vowel)
                )
                label = syllable or "—"
                display = label + (" ·" if rare and syllable else "")
                annotation = (
                    self.course.pronunciation_hint(consonant, vowel, self.current_coda)
                    if syllable else ""
                )
                item = QTableWidgetItem("")
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setToolTip(self.course.hint(consonant, vowel, self.current_coda))
                if syllable is None:
                    item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.table.setItem(row, column, item)
                self._set_table_cell(row, column, display, annotation)
        self._paint_table(self._is_dark_theme())

    def _set_table_cell(self, row, column, title, annotation):
        container = QWidget()
        container.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(1, 0, 1, 0)
        layout.setSpacing(0)
        glyph = QLabel(title)
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        glyph.setFont(QFont("", 25, QFont.Weight.Bold))
        layout.addWidget(glyph)
        if annotation:
            note = QLabel(annotation, objectName="phonetic")
            note.setAlignment(Qt.AlignmentFlag.AlignCenter)
            note.setWordWrap(True)
            layout.addWidget(note)
        self.table.setCellWidget(row, column, container)

    def _is_dark_theme(self):
        mode = self.theme_combo.currentData()
        scheme = QApplication.instance().styleHints().colorScheme()
        return mode == "dark" or (mode == "system" and scheme == Qt.ColorScheme.Dark)

    def _paint_table(self, dark):
        for row, consonant in enumerate(self.course.consonants):
            for column, vowel in enumerate(self.course.vowels):
                item = self.table.item(row, column)
                if item is None:
                    continue
                rare = self.course.is_rare(consonant) or (
                    self.course.key == "ru" and uncommon(consonant, vowel)
                )
                soft = self.course.key == "ru" and vowel in SOFT_VOWELS
                color = (
                    "#493c27" if rare else "#283e59" if soft else "#263244"
                ) if dark else (
                    "#fff4df" if rare else "#eef5ff" if soft else "#ffffff"
                )
                item.setBackground(QColor(color))
        if self.course.key == "ru":
            self.legend.setText(
                ("深灰：通常配硬音　深蓝：通常配软音　棕黄 ·：少见组合" if dark else
                 "白色：通常配硬音　浅蓝：通常配软音　浅黄 ·：少见组合") +
                "　｜　ъ、ь 是符号，不列作辅音"
            )
        elif self.course.is_hangul:
            self.legend.setText("ㅇ 作声母时不发音　｜　收音依拼写显示，实际读音随词中位置变化")
        else:
            self.legend.setText("· 外来词或少见字母组合　｜　拼写规则和地区读音见上方说明")
        self.table.viewport().update()

    def change_course(self, index):
        if index < 0:
            return
        key = self.course_combo.itemData(index)
        course = COURSES.get(key)
        if course is None or course.key == self.course.key:
            return
        self._save_course_settings()
        self.speaker.stop()
        self.speaker.deleteLater()
        if self.engine:
            self.engine.stop()
            self.engine.deleteLater()
        self.course = course
        self.current_coda = ""
        self.current_text = course.syllable(course.consonants[0], course.vowels[0]) or ""
        self.settings.setValue("language", course.key)
        self.engine, self.voices = language_engine(self, course.locale)
        self.speaker = Speaker(self.engine, self, course.locale)
        self._connect_speaker()
        self.voice_combo.blockSignals(True)
        self.voice_combo.clear()
        self.voice_combo.addItems([voice.name() for voice in self.voices] or [f"未安装{course.title}声音"])
        saved_voice = self.settings.value(self._setting_key("voice"), "")
        voice_index = self.voice_combo.findText(saved_voice)
        if voice_index >= 0:
            self.voice_combo.setCurrentIndex(voice_index)
        self.voice_combo.setEnabled(bool(self.voices))
        self.voice_combo.blockSignals(False)
        self.rate_combo.setCurrentIndex(max(0, min(2, self.settings.value(self._setting_key("rate"), 1, type=int))))
        self.repeat_combo.setCurrentIndex(max(0, min(2, self.settings.value(self._setting_key("repeat"), 0, type=int))))
        self.volume.setValue(max(0, min(100, self.settings.value(self._setting_key("volume"), 85, type=int))))
        self.coda_combo.blockSignals(True)
        self.coda_combo.setCurrentIndex(0)
        self.coda_combo.setVisible(bool(course.codas))
        self.coda_label.setVisible(bool(course.codas))
        self.coda_combo.blockSignals(False)
        self._update_course_labels()
        self.status.setText(
            "准备好了 · 点击任一格子开始"
            if self.engine
            else f"未检测到{self.course.title}声音 · 请先查看「语音帮助」"
        )
        self._rebuild_table()
        self.table.setCurrentCell(0, 0)
        self.change_voice()
        self.change_rate()
        self.change_volume()
        self._paint_table(self._is_dark_theme())

    def change_coda(self, index):
        if index < 0 or not self.course.is_hangul:
            return
        self.current_coda = self.coda_combo.itemData(index)
        self._rebuild_table()
        row = max(0, self.table.currentRow())
        column = max(0, self.table.currentColumn())
        self.table.setCurrentCell(row, column)

    def change_theme(self, *_):
        mode = self.theme_combo.currentData()
        self.settings.setValue("appearance/theme", mode)
        self.settings.sync()
        hints = QApplication.instance().styleHints()
        self._changing_theme = True
        try:
            if mode == "system":
                hints.unsetColorScheme()
            else:
                hints.setColorScheme(Qt.ColorScheme.Dark if mode == "dark" else Qt.ColorScheme.Light)
        finally:
            self._changing_theme = False
        self.system_theme_changed(hints.colorScheme())

    def system_theme_changed(self, scheme):
        if self._changing_theme:
            return
        mode = self.theme_combo.currentData()
        dark = mode == "dark" or (mode == "system" and scheme == Qt.ColorScheme.Dark)
        app = QApplication.instance()
        palette = QPalette()
        for role, color in {
            QPalette.ColorRole.Window: "#171e29" if dark else "#f4f6fa",
            QPalette.ColorRole.WindowText: "#e5edf8" if dark else "#243651",
            QPalette.ColorRole.Base: "#263244" if dark else "#ffffff",
            QPalette.ColorRole.Text: "#e5edf8" if dark else "#243651",
            QPalette.ColorRole.Button: "#2e3e55" if dark else "#eaf0fa",
            QPalette.ColorRole.ButtonText: "#e5edf8" if dark else "#243651",
            QPalette.ColorRole.Highlight: "#285fcb",
            QPalette.ColorRole.HighlightedText: "#ffffff",
            QPalette.ColorRole.ToolTipBase: "#263244" if dark else "#ffffff",
            QPalette.ColorRole.ToolTipText: "#e5edf8" if dark else "#243651",
        }.items():
            palette.setColor(QPalette.ColorGroup.All, role, QColor(color))
        app.setPalette(palette)
        style = STYLE
        if dark:
            style = re.sub(r"#[0-9a-fA-F]{6}|\bwhite\b",
                           lambda match: DARK_COLORS.get(match.group(), match.group()), style)
            # 高亮与主按钮仍使用白字，避免跟随普通表面的颜色替换。
            style += "QPushButton#primary { color: #ffffff; } QTableWidget { selection-color: #ffffff; }"
        app.setStyleSheet(style)
        self._paint_table(dark)

    def selection_changed(self, row, col, *_):
        if row < 0 or col < 0:
            return
        if row >= len(self.course.consonants) or col >= len(self.course.vowels):
            return
        consonant = self.course.consonants[row]
        vowel = self.course.vowels[col]
        syllable = self.course.syllable(consonant, vowel, self.current_coda)
        self.current_text = syllable or ""
        self.syllable.setText(syllable or "—")
        coda_text = f" + {self.current_coda}" if self.current_coda else ""
        self.formula.setText(f"{consonant} + {self.course.display_vowel(vowel)}{coda_text}")
        self.transcription.setText(self.course.pronunciation_hint(consonant, vowel, self.current_coda))
        self.hint.setText(self.course.hint(consonant, vowel, self.current_coda))

    def play_cell(self, row, col):
        self.selection_changed(row, col)
        if self.current_text:
            self.speaker.play([self.current_text], self.repeat_combo.currentIndex() + 1)

    def show_letter(self, letter):
        self.current_text = letter
        self.table.clearSelection()
        self.syllable.setText(letter)
        kind = "元音" if letter in self.course.vowels else "辅音字母 / 声母"
        display = self.course.display_vowel(letter) if letter in self.course.vowels else letter
        self.formula.setText(f"{kind} · {display}")
        if letter in self.course.vowels:
            self.transcription.setText(self.course.pronunciation_hint_for_vowel(letter))
        elif letter in self.course.consonants:
            self.transcription.setText(self.course.pronunciation_hint_for_consonant(letter))
        else:
            self.transcription.clear()
        self.hint.setText(
            "单个字母试听 · 系统可能读出字母名称；辅音字母名称不等于纯辅音音素。"
        )

    def play_letter(self, letter):
        self.show_letter(letter)
        speech_text = (
            self.course.syllable("ء", letter) or letter
            if self.course.key == "ar" and letter in self.course.vowels
            else letter
        )
        self.speaker.play([speech_text], self.repeat_combo.currentIndex() + 1)

    def replay(self):
        if self.current_text:
            self.speaker.play([self.current_text], self.repeat_combo.currentIndex() + 1)

    def play_row(self):
        row = max(0, self.table.currentRow())
        consonant = self.course.consonants[row]
        syllables = [
            syllable
            for vowel in self.course.vowels
            if (syllable := self.course.syllable(consonant, vowel, self.current_coda))
        ]
        self.speaker.play(syllables, self.repeat_combo.currentIndex() + 1)

    def play_random(self):
        choices = [
            (row, column)
            for row, consonant in enumerate(self.course.consonants)
            for column, vowel in enumerate(self.course.vowels)
            if self.course.syllable(consonant, vowel, self.current_coda)
            and not self.course.is_rare(consonant)
            and not (self.course.key == "ru" and uncommon(consonant, vowel))
        ]
        if not choices:
            return
        row, col = random.choice(choices)
        self.table.setCurrentCell(row, col)
        self.play_cell(row, col)

    def stop(self):
        self.speaker.stop()
        self.status.setText("已停止 · 点击格子重新播放")

    def on_started(self, syllable):
        if syllable in self.course.vowels or syllable in self.course.consonants:
            self.show_letter(syllable)
        else:
            for row, consonant in enumerate(self.course.consonants):
                for column, vowel in enumerate(self.course.vowels):
                    if self.course.syllable(consonant, vowel, self.current_coda) == syllable:
                        self.table.setCurrentCell(row, column)
                        self.table.item(row, column).setSelected(True)
                        self.selection_changed(row, column)
                        self.table.scrollToItem(self.table.item(row, column))
                        break
        self.status.setText(f"正在朗读：{syllable} · 跟着声音练习")

    def on_error(self, message):
        self.status.setText("发音失败：" + message)

    def change_voice(self, *_):
        index = self.voice_combo.currentIndex()
        if self.engine and 0 <= index < len(self.voices):
            self.speaker.stop()
            self.engine.setVoice(self.voices[index])

    def change_rate(self, *_):
        if self.engine:
            self.engine.setRate(self.rate_combo.currentData())

    def change_volume(self, *_):
        if self.engine:
            self.engine.setVolume(self.volume.value() / 100)

    def show_help(self):
        QMessageBox.information(
            self,
            f"{self.course.title}声音与学习说明",
            f"本应用离线调用系统{self.course.title}语音，不上传内容。\n\n"
            "点击顶部元音或左侧辅音 / 声母，可单独朗读；也可点击表格组合。"
            "单个字母可能按字母名称朗读，不等同于纯辅音音素。\n\n"
            f"{self.course.notice}\n\n"
            "如果声音不可用，请到系统语音设置安装对应语言声音后重新打开应用。"
            "系统 TTS 不是经教师逐项审校的音素录音；实际单词还可能受拼写位置、重音、"
            "连音、音变或地区发音影响。\n\n"
            "空格 / 回车：重听；方向键：选格；Esc：停止。快速点新格会取消之前的朗读。",
        )

    def closeEvent(self, event):
        self.speaker.stop()
        self._save_course_settings()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("JobsRussianTrainer")
    app.setOrganizationName("Jobs")
    app.setStyle("Fusion")
    window = TrainerWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
