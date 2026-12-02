using UnrealBuildTool;
public class EcuFxTarget : TargetRules
{
    public EcuFxTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_5;
    }
}
