export const dataBR = (data: string | null) => data ? data.split('-').reverse().join('/') : 'Sem validade'
