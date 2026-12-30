#import "Olcum.h"
#import <onnxruntime/onnxruntime_c_api.h>

void MisolaOlcumuKapat(void) {
  // Asıl kapatan bu: ortam kurulurken okunur, gönderen parça hiç oluşmaz
  setenv("ORT_DISABLE_TELEMETRY", "1", 1);
  // Kitaplığın kendi kapatma çağrısı da yapılır. Yeni bir sürüm değişkeni tanımazsa olayları bu durdurur
  const OrtApi *api = OrtGetApiBase()->GetApi(ORT_API_VERSION);
  OrtEnv *ortam = NULL;
  OrtStatus *hata = api->CreateEnv(ORT_LOGGING_LEVEL_ERROR, "misola", &ortam);
  if (hata == NULL) hata = api->DisableTelemetryEvents(ortam);
  if (hata != NULL) api->ReleaseStatus(hata);
  if (ortam != NULL) api->ReleaseEnv(ortam);
}
