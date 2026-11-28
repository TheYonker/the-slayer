// The Slayer launcher: opens the game in its own app window (Microsoft Edge
// app mode - no tabs, no address bar). Built by build_app.py.
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

static class SlayerLauncher
{
    [STAThread]
    static void Main()
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string index = Path.Combine(dir, "index.html");
        if (!File.Exists(index))
        {
            MessageBox.Show("index.html was not found next to The Slayer.exe.\nKeep the exe in the game folder.",
                            "The Slayer", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }
        string url = new Uri(index).AbsoluteUri;

        string[] candidates = {
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Microsoft\Edge\Application\msedge.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Microsoft\Edge\Application\msedge.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Google\Chrome\Application\chrome.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Google\Chrome\Application\chrome.exe"),
        };
        string browser = null;
        foreach (string c in candidates) if (File.Exists(c)) { browser = c; break; }

        if (browser == null)
        {
            Process.Start(index);   // fall back to the default browser
            return;
        }
        string profile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "TheSlayer");
        string args = string.Format(
            "--app=\"{0}\" --user-data-dir=\"{1}\" --window-size=1560,1010 --no-first-run --no-default-browser-check --disable-features=Translate",
            url, profile);
        Process.Start(new ProcessStartInfo(browser, args) { UseShellExecute = false });
    }
}
