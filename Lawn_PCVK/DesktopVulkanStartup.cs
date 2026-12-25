using System;


namespace Sexy;

internal sealed class DesktopVulkanStartup
{
	private SexyAppBase pending;

	internal bool Presented;



	internal void Request(SexyAppBase app)
	{
		pending = app;
		Note("LOAD_QUEUED_UNTIL_FIRST_PRESENT", safe: true);
	}

	internal void RunIfReady()
	{
		if (!Presented || pending == null)
		{
			return;
		}
		SexyAppBase sexyAppBase = pending;
		pending = null;
		if (sexyAppBase.WantsToExit || sexyAppBase.mShutdown)
		{
			return;
		}
		Note("LOAD_SERIAL_ENTER", safe: true);
		try
		{
			sexyAppBase.LoadingThreadProcStub();
			Note("LOAD_SERIAL_RETURN", safe: true);
		}
		catch (System.Exception ex)
		{
			Note("LOAD_SERIAL_FAILED type=" + ex.GetType().Name, safe: true);
			throw;
		}
	}

	internal static void Note(string message, bool safe)
	{
		Console.WriteLine("PVZ_VK_STARTUP " + message + " policy=" + (safe ? "serial-after-first-present" : "stock-worker"));
		Console.Out.Flush();
	}
}
