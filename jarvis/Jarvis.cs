// Abre o Jarvis sem janela preta. Compilado por atalhos.py com o csc que vem no Windows.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Jarvis")]
[assembly: AssemblyProduct("Jarvis")]
[assembly: AssemblyDescription("Jarvis, assistente de voz")]
[assembly: AssemblyVersion("2.1.0.0")]

static class Programa
{
    [STAThread]
    static int Main()
    {
        string pasta = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                     @"AssistenteVoz\ambiente\Scripts\pythonw.exe");
        string ilha = Path.Combine(pasta, @"jarvis\ilha.pyw");
        string erro = !File.Exists(ilha) ? "Deixe o Jarvis.exe na pasta do projeto e use um atalho para abri-lo de outro lugar."
                    : !File.Exists(python) ? "O Jarvis ainda não foi instalado. Abra o Instalar.cmd primeiro." : null;
        if (erro == null)
        {
            try
            {
                Process.Start(new ProcessStartInfo(python, "\"" + ilha + "\"") { UseShellExecute = false, WorkingDirectory = pasta });
                return 0;
            }
            catch (Exception e) { erro = "Não consegui abrir o Jarvis: " + e.Message; }
        }
        MessageBox.Show(erro, "Jarvis", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        return 1;
    }
}
