#import <Foundation/Foundation.h>

/// ONNX Runtime'ın kullanım ölçümünü kapatır. Açık kalırsa ilk ortam kurulunca Microsoft'a aygıt kimliği, işlemci ve model bilgisi gider.
/// İlk ORTEnv'den önce çağrılır, sonrası geçtir.
FOUNDATION_EXPORT void MisolaOlcumuKapat(void);
