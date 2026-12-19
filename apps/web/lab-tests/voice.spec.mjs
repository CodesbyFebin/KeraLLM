import {test,expect} from '@playwright/test';

// Actual Next proxy + FastAPI + SQLite. This gateway fixture intentionally has
// no provider credential; no successful synthesis/transcription is fabricated.
test('inline KeraVoice reaches the authenticated speech endpoints and fails closed without configured Sarvam',async({page})=>{
 await page.goto('/studio/index.html#voice');
 await expect(page.locator('#settings')).toBeEnabled();
 await page.locator('#sarvamText').fill('നമസ്കാരം');
 await page.locator('#sarvamSettings').click();
 await page.locator('#cloudConsent').check();
 await page.locator('#token').fill('z'.repeat(40));
 await page.locator('#close').click();
 const rejected=page.waitForResponse(r=>r.url().endsWith('/api/cowork/sarvam/speech'));
 await page.locator('#sarvamSpeak').click();
 expect((await rejected).status()).toBe(401);
 await expect(page.locator('#cw-sarvam-status')).toContainText('Gateway HTTP 401');
 await page.locator('#sarvamSettings').click();
 await page.locator('#token').fill('a'.repeat(40));
 await page.locator('#close').click();
 const unavailable=page.waitForResponse(r=>r.url().endsWith('/api/cowork/sarvam/speech'));
 await page.locator('#sarvamSpeak').click();
 expect((await unavailable).status()).toBe(503);
 await expect(page.locator('#cw-sarvam-status')).toContainText('Gateway HTTP 503');
 await expect(page.locator('#sarvamAudio')).toBeHidden();
 await expect(page.locator('#sarvamPending')).toBeHidden();
 await expect(page.locator('#sarvamDownloadAudio')).toBeDisabled();
 // Authored valid PCM WAV test input, never a claimed human recording.
 const wav=Buffer.alloc(44+3200);
 wav.write('RIFF',0);wav.writeUInt32LE(wav.length-8,4);wav.write('WAVEfmt ',8);
 wav.writeUInt32LE(16,16);wav.writeUInt16LE(1,20);wav.writeUInt16LE(1,22);
 wav.writeUInt32LE(16000,24);wav.writeUInt32LE(32000,28);wav.writeUInt16LE(2,32);
 wav.writeUInt16LE(16,34);wav.write('data',36);wav.writeUInt32LE(wav.length-44,40);
 await page.locator('#sarvamFile').setInputFiles({name:'silent-boundary-test.wav',mimeType:'audio/wav',buffer:wav});
 const stt=page.waitForResponse(r=>r.url().endsWith('/api/cowork/sarvam/transcribe'));
 await page.locator('#sarvamSTT').click();
 expect((await stt).status()).toBe(503);
 await expect(page.locator('#cw-sarvam-status')).toContainText('Gateway HTTP 503');
 await expect(page.locator('#sarvamExportTranscript')).toBeDisabled();
 await page.reload();await page.locator('#sarvamSettings').click();
 await expect(page.locator('#token')).toHaveValue('');
});
