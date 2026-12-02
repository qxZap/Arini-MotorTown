using UnrealBuildTool;
public class EcuFxTools : ModuleRules
{
    public EcuFxTools(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "UnrealEd", "Niagara", "NiagaraCore", "NiagaraEditor", "NiagaraShader", "AssetRegistry", "GraphEditor", "Sequencer", "Slate", "SlateCore", "ToolMenus", "EditorFramework", "MovieScene", "PropertyEditor", "ViewportInteraction" });
    }
}

