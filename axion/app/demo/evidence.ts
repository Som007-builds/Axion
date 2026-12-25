export const sources = [
  {
    author: 'Wang et al.',
    title: 'Self-Consistency Improves Chain of Thought Reasoning in Language Models',
    version: '2203.11171v4',
    label: 'The accuracy gain',
    page: 5,
    location: '§3.2 · Table 2',
    quote: 'We report the results of self-consistency averaged over 10 runs, where we sampled 40 outputs independently from the decoder in each run.',
    interpretation: 'On GSM8K, PaLM-540B rose from 56.5% to 74.4%. The authors also flag the extra computation on page 9.',
  },
  {
    author: 'Wei et al.',
    title: 'Chain-of-Thought Prompting Elicits Reasoning in Large Language Models',
    version: '2201.11903v6',
    label: 'The baseline',
    page: 4,
    location: 'Experimental setup',
    quote: 'We sample from the models via greedy decoding',
    interpretation: 'The baseline follows a single reasoning path. Both accuracy figures in this example come from Wang’s comparison, so the model and dataset stay the same.',
  },
  {
    author: 'Zhou et al.',
    title: 'Least-to-Most Prompting Enables Complex Reasoning in Large Language Models',
    version: '2205.10625v3',
    label: 'Another way to reason',
    page: 1,
    location: 'Abstract',
    quote: 'break down a complex problem into a series of simpler subproblems and then solve them in sequence.',
    interpretation: 'This offers another use for a limited budget. Include every intermediate prompt and response in the cost of solving a problem. This paper supplies the alternative method, not a third score.',
  },
]

export const pdf = (source: typeof sources[number]) =>
  `https://arxiv.org/pdf/${source.version}#page=${source.page}`

export const question = 'Does voting still improve math accuracy on the same inference budget?'
export const finding = 'On GSM8K, Wang et al. report 56.5% accuracy with greedy decoding and 74.4% with self-consistency for PaLM-540B.'
export const plan = 'Use one available model and the same held-out questions. Give each method the same spending cap per problem. Compare greedy decoding, majority voting and sequential decomposition. Count all input and output tokens at fixed prices. Score unfinished answers as wrong.'
export const rule = 'Choose voting only if it improves accuracy by at least 3 percentage points over greedy decoding within the cap.'
export const simulation = 'In a fictional 100-question pilot, greedy decoding solves 61, voting solves 62 and decomposition solves 64. All three stay within the cap.'
export const revision = 'Keep greedy decoding as the baseline. Voting gains only 1 point, below the 3-point threshold. Test decomposition on a larger independent set before choosing it.'

export function brief(updated: boolean) {
  return [
    '# Axion · One answer or forty?', question,
    '## Published evidence', finding,
    'The reported 17.9 percentage point gain used 40 samples per question for voting. Performance at equal cost is unresolved.',
    '## Proposed experiment', plan, rule,
    ...(updated ? ['## Simulated update · fictional data', simulation, revision] :
      ['## Decision', 'Run the matched-budget comparison before claiming an efficiency gain.']),
    '## Sources',
    ...sources.map(s => `**${s.author}** [${s.title}](${pdf(s)}), ${s.location}, PDF p. ${s.page}.\n\n> ${s.quote}\n\n${s.interpretation}`),
    'Scope limited to three selected papers. No model was run for this example.',
  ].join('\n\n')
}
