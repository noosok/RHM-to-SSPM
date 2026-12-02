importScripts('vendor/fflate.js', 'converter.js');
self.onmessage = async ({ data }) => {
  try {
    const bytes = await RHMConverter.convert(new Uint8Array(data));
    self.postMessage({ bytes: bytes.buffer }, [bytes.buffer]);
  } catch (error) {
    self.postMessage({ error: error.message || 'This map could not be converted.' });
  }
};
