using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

namespace DarkwarBotLauncher
{
    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string pythonw = Path.Combine(baseDir, "runtime", "python", "pythonw.exe");
            string appDir = Path.Combine(baseDir, "app");
            string launcherScript = Path.Combine(appDir, "launcher.py");

            if (!File.Exists(pythonw))
            {
                MessageBox.Show(
                    "ไม่พบ Portable Python ที่:\n" + pythonw + "\n\nกรุณาติดตั้งโปรแกรมใหม่อีกครั้ง",
                    "Darkwar Zombie Auto-Bot",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return;
            }

            if (!File.Exists(launcherScript))
            {
                MessageBox.Show(
                    "ไม่พบไฟล์ Launcher ที่:\n" + launcherScript + "\n\nกรุณาติดตั้งโปรแกรมใหม่อีกครั้ง",
                    "Darkwar Zombie Auto-Bot",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return;
            }

            try
            {
                ProcessStartInfo psi = new ProcessStartInfo
                {
                    FileName = pythonw,
                    Arguments = "\"" + launcherScript + "\"",
                    WorkingDirectory = appDir,
                    UseShellExecute = false
                };
                psi.EnvironmentVariables["PYTHONUTF8"] = "1";
                psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
                Process.Start(psi);
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "ไม่สามารถเปิดโปรแกรมได้:\n" + ex.Message,
                    "Darkwar Zombie Auto-Bot",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
            }
        }
    }
}
