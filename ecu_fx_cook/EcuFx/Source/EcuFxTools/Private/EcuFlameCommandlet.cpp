#include "EcuFlameCommandlet.h"
#include "NiagaraScript.h"
#include "NiagaraGraph.h"
#include "NiagaraScriptVariable.h"
#include "NiagaraScriptSource.h"
#include "NiagaraSystem.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraNodeOutput.h"
#include "NiagaraNodeFunctionCall.h"
#include "NiagaraSpriteRendererProperties.h"
#include "NiagaraEmitterFactoryNew.h"
#include "NiagaraSystemFactoryNew.h"
#include "NiagaraEditorUtilities.h"
#include "NiagaraCommon.h"
#include "ViewModels/Stack/NiagaraStackGraphUtilities.h"
#include "ViewModels/Stack/NiagaraParameterHandle.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Materials/MaterialInterface.h"
#include "UObject/SavePackage.h"
#include "Misc/PackageName.h"

#define ECU(Verb, Fmt, ...) UE_LOG(LogTemp, Verb, TEXT("ECUFX " Fmt), ##__VA_ARGS__)

static const TCHAR* ProbeModules[] = {
    TEXT("/Niagara/Modules/Emitter/EmitterState.EmitterState"),
    TEXT("/Niagara/Modules/Emitter/SpawnBurst_Instantaneous.SpawnBurst_Instantaneous"),
    TEXT("/Niagara/Modules/Spawn/Initialization/InitializeParticle.InitializeParticle"),
    TEXT("/Niagara/Modules/Spawn/Velocity/AddVelocityInCone.AddVelocityInCone"),
    TEXT("/Niagara/Modules/Update/Lifetime/ParticleState.ParticleState"),
    TEXT("/Niagara/Modules/Solvers/SolveForcesAndVelocity.SolveForcesAndVelocity"),
    TEXT("/Niagara/DynamicInputs/Multiply/Multiply_Float.Multiply_Float"),
    TEXT("/Niagara/DynamicInputs/Divide/Divide_Float.Divide_Float"),
    TEXT("/Niagara/DynamicInputs/UniformRange/UniformRangedFloat.UniformRangedFloat"),
    TEXT("/Niagara/DynamicInputs/TypeConversions/Vector2DFromFloat.Vector2DFromFloat"),
};

static UNiagaraScript* Script(const TCHAR* Path)
{
    UNiagaraScript* S = LoadObject<UNiagaraScript>(nullptr, Path);
    if (!S) ECU(Fatal, "missing %s", Path);
    return S;
}

static void Probe()
{
    for (const TCHAR* Path : ProbeModules)
    {
        UNiagaraScriptSource* Src = Cast<UNiagaraScriptSource>(Script(Path)->GetLatestSource());
        ECU(Display, "== %s", Path);
        for (const auto& Pair : Src->NodeGraph->GetAllMetaData())
            if (Pair.Key.GetName().ToString().StartsWith(TEXT("Module.")))
                ECU(Display, "  %s : %s", *Pair.Key.GetName().ToString(), *Pair.Key.GetType().GetName());
    }
}

// The flame's emitter: one burst per activation, flying along local +X.
struct FBuilder
{
    UNiagaraEmitter* Emitter = nullptr;
    FVersionedNiagaraEmitterData* Data = nullptr;
    TSet<FNiagaraVariable> Known;

    UNiagaraNodeOutput* Output(ENiagaraScriptUsage Usage)
    {
        UNiagaraGraph* G = CastChecked<UNiagaraScriptSource>(Data->GraphSource)->NodeGraph;
        for (UEdGraphNode* N : G->Nodes)
            if (UNiagaraNodeOutput* O = Cast<UNiagaraNodeOutput>(N))
                if (O->GetUsage() == Usage) return O;
        ECU(Fatal, "no output node for usage %d", (int)Usage);
        return nullptr;
    }

    UNiagaraScriptVariable* Input(UNiagaraNodeFunctionCall* Fn, const TCHAR* Name)
    {
        UNiagaraScriptVariable* SV = Fn->GetCalledGraph()->GetScriptVariable(FName(FString(TEXT("Module.")) + Name));
        if (!SV) ECU(Fatal, "%s has no input '%s'", *Fn->GetFunctionName(), Name);
        return SV;
    }

    FNiagaraParameterHandle Aliased(UNiagaraNodeFunctionCall* Fn, const TCHAR* Name)
    {
        return FNiagaraParameterHandle::CreateAliasedModuleParameterHandle(FNiagaraParameterHandle::CreateModuleParameterHandle(FName(Name)), Fn);
    }

    UEdGraphPin& Pin(UNiagaraNodeFunctionCall* Fn, const TCHAR* Name)
    {
        UNiagaraScriptVariable* SV = Input(Fn, Name);
        return FNiagaraStackGraphUtilities::GetOrCreateStackFunctionInputOverridePin(*Fn, Aliased(Fn, Name), SV->Variable.GetType(), SV->Metadata.GetVariableGuid(), FGuid());
    }

    void Link(UNiagaraNodeFunctionCall* Fn, const TCHAR* Name, const TCHAR* Param)
    {
        FNiagaraStackGraphUtilities::SetLinkedValueHandleForFunctionInput(Pin(Fn, Name), FNiagaraParameterHandle(FName(Param)), Known);
    }

    UNiagaraNodeFunctionCall* Dynamic(UNiagaraNodeFunctionCall* Fn, const TCHAR* Name, const TCHAR* Path)
    {
        UNiagaraNodeFunctionCall* Out = nullptr;
        FNiagaraStackGraphUtilities::SetDynamicInputForFunctionInput(Pin(Fn, Name), Script(Path), Out);
        return Out;
    }

    // A constant input is a rapid-iteration parameter on the stage's script, as the stock emitter factory writes them.
    template <typename T>
    void Constant(UNiagaraScript* Stage, UNiagaraNodeFunctionCall* Fn, const TCHAR* Name, const T& Value)
    {
        UNiagaraScriptVariable* SV = Input(Fn, Name);
        FString RIName = FNiagaraUtilities::CreateRapidIterationConstantName(Aliased(Fn, Name).GetParameterHandleString(), *Emitter->GetUniqueEmitterName(), Stage->GetUsage());
        FNiagaraVariable V(SV->Variable.GetType(), FName(RIName));
        V.SetValue(Value);
        Stage->RapidIterationParameters.SetParameterData(V.GetData(), V, true);
    }
};

static const TCHAR* SysPath = TEXT("/Game/MoreTuning/FX/NS_QX_ExhaustFlame");

static int32 Build()
{
    struct FUser { const TCHAR* Name; float Default; };
    // Size cm (sprite), Length cm (reach), Spread degrees (full cone angle), Seconds (burst life).
    const FUser Users[] = { {TEXT("Size"), 12}, {TEXT("Length"), 120}, {TEXT("Spread"), 16}, {TEXT("Energy"), 0.6f},
                            {TEXT("BlueShare"), 0.25f}, {TEXT("TipStart"), 0.7f}, {TEXT("Seconds"), 0.25f} };

    // A rebuild starts from nothing: an old copy on disk would half-load into the new package and refuse to save.
    IFileManager::Get().Delete(*FPackageName::LongPackageNameToFilename(SysPath, FPackageName::GetAssetPackageExtension()));
    UPackage* Pkg = CreatePackage(SysPath);
    UNiagaraSystem* System = NewObject<UNiagaraSystem>(Pkg, FName(*FPackageName::GetShortName(SysPath)), RF_Public | RF_Standalone | RF_Transactional);
    UNiagaraSystemFactoryNew::InitializeSystem(System, true);
    {
        // The emitter follows the system's life cycle, whose default loop is 5 s: that would re-burst a held flame.
        FNiagaraVariable Loop(FNiagaraTypeDefinition::GetFloatDef(), TEXT("Constants.SystemState.Loop Duration"));
        Loop.SetValue(1000000.0f);
        // Set on both: the compile syncs a constant across the system's spawn and update scripts.
        System->GetSystemSpawnScript()->RapidIterationParameters.SetParameterData(Loop.GetData(), Loop, true);
        System->GetSystemUpdateScript()->RapidIterationParameters.SetParameterData(Loop.GetData(), Loop, true);
    }

    FBuilder B;
    for (const FUser& U : Users)
    {
        FNiagaraVariable V(FNiagaraTypeDefinition::GetFloatDef(), FName(FString(TEXT("User.")) + U.Name));
        System->GetExposedParameters().AddParameter(V, true, false);
        System->GetExposedParameters().SetParameterValue<float>(U.Default, V);
        B.Known.Add(V);
    }

    B.Emitter = NewObject<UNiagaraEmitter>(GetTransientPackage(), TEXT("Flame"), RF_Transactional);
    UNiagaraEmitterFactoryNew::InitializeEmitter(B.Emitter, false);
    B.Emitter->SetUniqueEmitterName(TEXT("Flame"));
    B.Data = B.Emitter->GetLatestEmitterData();
    B.Data->SimTarget = ENiagaraSimTarget::GPUComputeSim;
    B.Data->bLocalSpace = true;  // follows the pipe it is attached to
    B.Data->CalculateBoundsMode = ENiagaraEmitterCalculateBoundMode::Fixed;  // GPU sims need fixed bounds
    B.Data->FixedBounds = FBox(FVector(-100, -800, -800), FVector(3000, 800, 800));

    UNiagaraScript* EmitterUpdate = B.Data->EmitterUpdateScriptProps.Script;
    UNiagaraScript* ParticleSpawn = B.Data->SpawnScriptProps.Script;
    UNiagaraNodeOutput* EU = B.Output(ENiagaraScriptUsage::EmitterUpdateScript);
    UNiagaraNodeOutput* PS = B.Output(ENiagaraScriptUsage::ParticleSpawnScript);
    UNiagaraNodeOutput* PU = B.Output(ENiagaraScriptUsage::ParticleUpdateScript);

    // Infinite loop of a very long loop = one burst per Activate(); the owner deactivates or destroys it.
    UNiagaraNodeFunctionCall* State = FNiagaraStackGraphUtilities::AddScriptModuleToStack(Script(ProbeModules[0]), *EU);
    B.Constant(EmitterUpdate, State, TEXT("Loop Duration"), 1000000.0f);
    UNiagaraNodeFunctionCall* Burst = FNiagaraStackGraphUtilities::AddScriptModuleToStack(Script(ProbeModules[1]), *EU);
    B.Constant(EmitterUpdate, Burst, TEXT("Spawn Count"), int32(64));

    // Lifetime = Seconds * random(0.35, 1): the burst thins out over Seconds.
    UNiagaraNodeFunctionCall* Init = FNiagaraStackGraphUtilities::AddScriptModuleToStack(Script(ProbeModules[2]), *PS);
    UNiagaraNodeFunctionCall* Life = B.Dynamic(Init, TEXT("Lifetime"), ProbeModules[6]);
    B.Link(Life, TEXT("A"), TEXT("User.Seconds"));
    UNiagaraNodeFunctionCall* Rand = B.Dynamic(Life, TEXT("B"), ProbeModules[8]);
    B.Constant(ParticleSpawn, Rand, TEXT("Minimum"), 0.35f);
    B.Constant(ParticleSpawn, Rand, TEXT("Maximum"), 1.0f);
    UNiagaraNodeFunctionCall* Size = B.Dynamic(Init, TEXT("Sprite Size"), ProbeModules[9]);
    UNiagaraScriptVariable* SizeIn = nullptr;
    for (const auto& Pair : Size->GetCalledGraph()->GetAllMetaData())
        if (Pair.Key.GetName().ToString().StartsWith(TEXT("Module.")) && Pair.Key.GetType() == FNiagaraTypeDefinition::GetFloatDef()) SizeIn = Pair.Value;
    if (!SizeIn) ECU(Fatal, "Vector2DFromFloat has no float input");
    B.Link(Size, *SizeIn->Variable.GetName().ToString().RightChop(7), TEXT("User.Size"));

    // Speed = Length / Seconds, so the longest-lived particles reach Length.
    UNiagaraNodeFunctionCall* Cone = FNiagaraStackGraphUtilities::AddScriptModuleToStack(Script(ProbeModules[3]), *PS);
    B.Constant(ParticleSpawn, Cone, TEXT("Cone Axis"), FVector3f(1, 0, 0));
    B.Link(Cone, TEXT("Cone Angle"), TEXT("User.Spread"));
    UNiagaraNodeFunctionCall* Speed = B.Dynamic(Cone, TEXT("Velocity Strength"), ProbeModules[7]);
    B.Link(Speed, TEXT("A"), TEXT("User.Length"));
    B.Link(Speed, TEXT("B"), TEXT("User.Seconds"));

    FNiagaraStackGraphUtilities::AddScriptModuleToStack(Script(ProbeModules[4]), *PU);
    FNiagaraStackGraphUtilities::AddScriptModuleToStack(Script(ProbeModules[5]), *PU);

    UNiagaraSpriteRendererProperties* Sprite = NewObject<UNiagaraSpriteRendererProperties>(B.Emitter, TEXT("Renderer"));
    Sprite->Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/MoreTuning/FX/M_QX_ExhaustFlame.M_QX_ExhaustFlame"));
    if (!Sprite->Material) ECU(Fatal, "flame material missing");
    auto Bind = [&](const TCHAR* MatParam, FNiagaraTypeDefinition Type, const TCHAR* Var) {
        FNiagaraMaterialAttributeBinding Bd;
        Bd.MaterialParameterName = MatParam;
        Bd.NiagaraVariable = FNiagaraVariableBase(Type, Var);
        Sprite->MaterialParameters.AttributeBindings.Add(Bd);
    };
    for (const TCHAR* N : { TEXT("Energy"), TEXT("BlueShare"), TEXT("TipStart"), TEXT("Spread") })
        Bind(N, FNiagaraTypeDefinition::GetFloatDef(), *(FString(TEXT("User.")) + N));
    Bind(TEXT("OwnerX"), FNiagaraTypeDefinition::GetVec3Def(), TEXT("Engine.Owner.SystemXAxis"));
    B.Emitter->AddRenderer(Sprite, B.Data->Version.VersionGuid);

    FNiagaraEditorUtilities::AddEmitterToSystem(*System, *B.Emitter, B.Emitter->GetExposedVersion().VersionGuid, true);

    for (FNiagaraEmitterHandle& H : System->GetEmitterHandles())
        for (UNiagaraRendererProperties* R : H.GetEmitterData()->GetRenderers())
            if (UNiagaraSpriteRendererProperties* S = Cast<UNiagaraSpriteRendererProperties>(R))
                for (FNiagaraMaterialAttributeBinding& Bd : S->MaterialParameters.AttributeBindings) Bd.CacheValues(H.GetInstance().Emitter);

    System->RequestCompile(false);
    System->WaitForCompilationComplete(true, false);
    bool Ok = System->IsValid();
    for (FNiagaraEmitterHandle& H : System->GetEmitterHandles())
    {
        FVersionedNiagaraEmitterData* D = H.GetEmitterData();
        TArray<UNiagaraScript*> Scripts;
        D->GetScripts(Scripts, false);
        for (UNiagaraScript* S : Scripts)
        {
            ENiagaraScriptCompileStatus St = S->GetLastCompileStatus();
            ECU(Display, "script %s status %d", *S->GetName(), (int)St);
            if (St == ENiagaraScriptCompileStatus::NCS_Error) Ok = false;
            for (const FNiagaraCompileEvent& Ev : S->GetVMExecutableData().LastCompileEvents)
                if (Ev.Severity >= FNiagaraCompileEventSeverity::Warning) ECU(Warning, "  %s", *Ev.Message);
        }
    }
    if (!Ok) { ECU(Error, "compile failed"); return 1; }

    FAssetRegistryModule::AssetCreated(System);
    Pkg->MarkPackageDirty();
    FSavePackageArgs Args;
    Args.TopLevelFlags = RF_Public | RF_Standalone;
    bool Saved = UPackage::SavePackage(Pkg, System, *FPackageName::LongPackageNameToFilename(SysPath, FPackageName::GetAssetPackageExtension()), Args);
    ECU(Display, "saved %d", Saved);
    return Saved ? 0 : 1;
}

int32 UEcuFlameCommandlet::Main(const FString& Params)
{
    if (Params.Contains(TEXT("-probe"))) { Probe(); return 0; }
    if (Params.Contains(TEXT("-verify")))
    {
        // Which parameters each compiled script reads: User.* here means the links took.
        UNiagaraSystem* S = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/MoreTuning/FX/NS_QX_ExhaustFlame.NS_QX_ExhaustFlame"));
        TArray<UNiagaraScript*> Scripts = { S->GetSystemSpawnScript(), S->GetSystemUpdateScript() };
        for (FNiagaraEmitterHandle& H : S->GetEmitterHandles()) Scripts.Add(H.GetEmitterData()->GetGPUComputeScript());
        for (UNiagaraScript* Sc : Scripts)
        {
            FString Names;
            for (const FNiagaraVariable& V : Sc->GetVMExecutableData().Parameters.Parameters) Names += V.GetName().ToString() + TEXT(" ");
            for (const FNiagaraVariableWithOffset& V : Sc->RapidIterationParameters.ReadParameterVariables())
            {
                FString N = V.GetName().ToString();
                if (!(N.Contains(TEXT("Loop Duration")) || N.Contains(TEXT("Spawn Count")) || N.Contains(TEXT("Cone Axis")) || N.Contains(TEXT("imum")))) continue;
                const uint8* P = Sc->RapidIterationParameters.GetParameterData(V);
                FString Val = V.GetType() == FNiagaraTypeDefinition::GetIntDef() ? FString::FromInt(*(const int32*)P)
                    : V.GetType() == FNiagaraTypeDefinition::GetFloatDef() ? FString::SanitizeFloat(*(const float*)P)
                    : V.GetType() == FNiagaraTypeDefinition::GetVec3Def() ? ((const FVector3f*)P)->ToString() : TEXT("?");
                ECU(Display, "  RI %s = %s", *N, *Val);
            }
            ECU(Display, "%s: %s", *Sc->GetName(), *Names);
        }
        return 0;
    }
    return Build();
}



