using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.XR;

[RequireComponent(typeof(Camera))]
public sealed class FrameXR : MonoBehaviour
{
    XRDisplaySubsystem display;
    XRInputSubsystem input;
    bool reported;
    bool background;

#if UNITY_EDITOR_LINUX
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Begin()
    {
        if (Camera.main != null && !Camera.main.TryGetComponent<FrameXR>(out _))
            Camera.main.gameObject.AddComponent<FrameXR>();
    }
#endif

    void OnEnable()
    {
        background = Application.runInBackground;
        Application.runInBackground = true;
        var displays = new List<XRDisplaySubsystemDescriptor>();
        var inputs = new List<XRInputSubsystemDescriptor>();
        SubsystemManager.GetSubsystemDescriptors(displays);
        SubsystemManager.GetSubsystemDescriptors(inputs);
        display = displays.Find(d => d.id == "LinuxXR Display")?.Create();
        input = inputs.Find(d => d.id == "LinuxXR Input")?.Create();
        display?.Start();
        if (display?.running == true) input?.Start();
        if (display?.running != true || input?.running != true)
        {
            Debug.LogError("[FrameXR] LinuxXR startup failed. Check the VR launcher and SteamVR.");
            enabled = false;
            return;
        }
        reported = false;
        Application.onBeforeRender += Track;
    }

    void Track()
    {
        var head = InputDevices.GetDeviceAtXRNode(XRNode.Head);
        if (!head.TryGetFeatureValue(CommonUsages.centerEyePosition, out var position) ||
            !head.TryGetFeatureValue(CommonUsages.centerEyeRotation, out var rotation)) return;
        transform.SetLocalPositionAndRotation(position, rotation);
        if (!reported && display.GetRenderPassCount() > 0)
        {
            Debug.Log($"[FrameXR] pipeline={GraphicsSettings.currentRenderPipeline?.GetType().Name} passes={display.GetRenderPassCount()} head pose received");
            reported = true;
        }
    }

    void OnDisable()
    {
        Application.onBeforeRender -= Track;
        input?.Stop();
        input?.Destroy();
        input = null;
        display?.Stop();
        display?.Destroy();
        display = null;
        Application.runInBackground = background;
        Debug.Log("[FrameXR] stopped");
    }
}
