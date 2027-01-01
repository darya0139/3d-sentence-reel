export type Palette = { dark: string; light: string; ember: string; halo: string; onDark: string; onLight: string; accentOnDark: string; accentOnLight: string };
const ember = 'radial-gradient(90% 52% at 50% 70%, #6b4a1d 0%, #37290f 45%, #17140a 100%)';
export const palettes: Record<string, Palette> = {
  olive: {
    dark: 'radial-gradient(120% 75% at 50% 62%, #59622f 0%, #3a4120 42%, #23280f 100%)',
    light: 'radial-gradient(120% 80% at 50% 45%, #f6eedc 0%, #e9dec6 55%, #d3c4a3 100%)',
    ember, halo: 'radial-gradient(circle at 50% 30%, #98a05a, #59622f 75%)',
    onDark: '#f3ead5', onLight: '#2a2f15', accentOnDark: '#ec9a4f', accentOnLight: '#a9561b',
  },
  gold: {
    dark: 'radial-gradient(120% 75% at 50% 62%, #3d2f12 0%, #1a150b 50%, #08080c 100%)',
    light: 'radial-gradient(120% 80% at 50% 45%, #fbf3df 0%, #eedfbc 55%, #d6bf88 100%)',
    ember, halo: 'radial-gradient(circle at 50% 30%, #e6b95a, #7a561b 75%)',
    onDark: '#fff6e0', onLight: '#241a06', accentOnDark: '#f2bd52', accentOnLight: '#8f6210',
  },
  navy: {
    dark: 'radial-gradient(120% 75% at 50% 62%, #27476f 0%, #16294a 45%, #0a1428 100%)',
    light: 'radial-gradient(120% 80% at 50% 45%, #f3f6fa 0%, #dde6f0 55%, #bccbdc 100%)',
    ember, halo: 'radial-gradient(circle at 50% 30%, #6f9fd4, #27476f 75%)',
    onDark: '#eef4fb', onLight: '#101f3a', accentOnDark: '#f0b45c', accentOnLight: '#a65f12',
  },
};
