using System;
using System.IO;

namespace Lawn
{
    internal static class DesktopStoragePath
    {
        public static string Prepare(string requested, string workingDirectory)
        {
            if (requested == null)
                return AppContext.BaseDirectory;
            if (string.IsNullOrWhiteSpace(requested))
                throw new ArgumentException("The storage directory cannot be empty.");
            string path = Path.GetFullPath(Environment.ExpandEnvironmentVariables(requested), workingDirectory);
            Directory.CreateDirectory(path);
            return path;
        }
    }
}
