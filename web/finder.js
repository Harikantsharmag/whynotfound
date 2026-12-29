// Reads an error message in the browser. The same patterns as whynotfound/errors.py.
// WhyNotFound, by Harikant Sharma.

const PATTERNS = [
  ['python', /No module named ['"]?([\w.]+)['"]?/],
  ['python', /Import ['"]([\w.]+)['"] could not be resolved/],
  ['node', /Cannot find (?:module|package) ['"]([^'"]+)['"]/],
  ['node', /Can't resolve ['"]([^'"]+)['"]/],
  ['node', /Failed to resolve import ['"]([^'"]+)['"]/],
  ['node', /Could not resolve ['"]([^'"]+)['"]/],
  ['command', /['"]?([^\s'"]+)['"]? is not recognized as (?:an internal|the name|a name)/],
  ['command', /The term ['"]([^'"]+)['"] is not recognized/],
  ['command', /command not found: ([^\s'"]+)/],
  ['command', /[Uu]nknown command:? ['"]?([^\s'"]+)/],
  ['command', /env: ['"‘]?([^\s'"’:]+)['"’]?: No such file/],
  ['command', /spawn (\S+) ENOENT/],
  ['command', /exec: "([^"]+)": executable file not found/],
  ['command', /Command ['"]([^'"]+)['"] not found/],
  ['command', /([^\s:]+): command not found/],
  ['command', /sh: (?:\d+: )?([^\s:]+): not found/],
];

const PIP_NAMES = {
  bs4: 'beautifulsoup4', cv2: 'opencv-python', dateutil: 'python-dateutil', docx: 'python-docx',
  dotenv: 'python-dotenv', fitz: 'PyMuPDF', git: 'GitPython', jwt: 'PyJWT', PIL: 'Pillow',
  serial: 'pyserial', skimage: 'scikit-image', sklearn: 'scikit-learn', yaml: 'PyYAML', zmq: 'pyzmq',
};

/** Returns [kind, name] for the last error in the text, or null. */
export function readError(text) {
  let best = null;
  for (const line of text.replace(/[‘’]/g, "'").replace(/[“”]/g, '"').split('\n')) {
    for (const [kind, pattern] of PATTERNS) {
      const found = line.match(pattern);
      if (found) { best = [kind, found[1]]; break; }
    }
  }
  return best;
}

/** An answer for an error that isn't one of the examples. A web page can't look into a computer. */
export function firstGuess(text) {
  const seen = readError(text) || (/^[@\w./-]{1,60}$/.test(text.trim()) ? ['command', text.trim()] : null);
  if (!seen) {
    return {
      name: 'this message', kind: 'error', status: 'missing', places: [], steps: [], prevent: '',
      headline: "I don't see a missing command or package in that text.",
      why: 'I look for messages such as "command not found", "No module named" and "Cannot find module".',
      step_note: 'Paste the line that names the missing thing',
    };
  }
  const [kind, name] = seen;
  const plain = /^[@\w./-]+$/.test(name) && !name.startsWith('-');
  const base = {
    name, status: 'missing', places: [], steps: [],
    headline: "A web page can't look inside your computer, but the tool can.",
    prevent: plain ? `On your computer, type: python3 whynotfound.pyz ${name}` : '',
  };
  if (kind === 'python') {
    const top = name.split('.')[0], pip = PIP_NAMES[top] || top;
    return { ...base, kind: 'Python package',
      why: pip === top ? `Most often, ${top} went into a different Python from the one you run.`
        : `You import ${top}, but its install name is ${pip}.`,
      step_note: 'Try this first', steps: [`python3 -m pip install ${pip}`] };
  }
  if (kind === 'node') {
    const own = /^[./]/.test(name);
    return { ...base, kind: own ? 'file' : 'Node package',
      why: own ? 'This is one of your own files. The usual reasons are a wrong folder, different capital letters or a missing file ending.'
        : `Most often, ${name} is in package.json but was never installed in this folder.`,
      step_note: own ? 'Compare the import with the real file name' : 'Try this first', steps: own ? [] : ['npm install'] };
  }
  return { ...base, kind: 'command',
    why: `Most often, ${name} is installed, but its folder isn't on your PATH.`,
    step_note: 'See which folders your terminal looks in', steps: ['echo $PATH'] };
}
