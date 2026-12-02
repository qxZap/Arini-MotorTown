#pragma once
#include "Commandlets/Commandlet.h"
#include "EcuFlameCommandlet.generated.h"

// -run=EcuFlame : builds /Game/MoreTuning/FX/NS_QX_ExhaustFlame (-probe: print stock module inputs).
UCLASS()
class UEcuFlameCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    virtual int32 Main(const FString& Params) override;
};
