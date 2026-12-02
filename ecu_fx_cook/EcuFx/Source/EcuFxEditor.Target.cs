using UnrealBuildTool;
public class EcuFxEditorTarget : TargetRules
{
    public EcuFxEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_5;
        ExtraModuleNames.Add("EcuFxTools");
    }
}
