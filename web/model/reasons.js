// The 26 reasons, in the same order as web/src/causes.py, in a few words each. tests/test_website.py compares the two.
export const COMMANDS = ['Folder isn’t listed', 'Terminal is too old', 'Wrong settings file', 'Only in this project', 'Several copies', 'Not allowed to run', 'Broken shortcut', 'Has another name', 'Needs python3 -m', 'Store shortcut', 'Typing mistake', 'Windows line ends', 'Not installed'];
export const PYTHON = ['In another Python', 'Environment is off', 'A private app', 'Other install name', 'Same file name', 'In another folder', 'Python removed it', 'Comes separately'];
export const NODE = ['Nobody installed it', 'Installed elsewhere', 'One folder too high', 'Capital letters', 'File ending missing'];
export const ALL = [...COMMANDS, ...PYTHON, ...NODE];
