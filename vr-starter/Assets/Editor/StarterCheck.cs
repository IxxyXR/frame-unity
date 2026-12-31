using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class StarterCheck
{
    public static void Validate()
    {
        var scene = EditorSceneManager.OpenScene("Assets/Scenes/Empty.unity");
        var camera = Camera.main;
        if (scene.rootCount != 1 || !camera || camera.transform.childCount != 0 ||
            !camera.GetUniversalAdditionalCameraData().allowXRRendering ||
            !(GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset) ||
            EditorBuildSettings.scenes.Length != 1 || EditorBuildSettings.scenes[0].path != scene.path)
            throw new InvalidOperationException("Invalid Frame VR starter");
        Debug.Log("[FrameXR] validated camera-only URP scene");
    }
}
