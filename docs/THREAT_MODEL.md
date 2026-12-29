# Threat model (beonux-ai)

| Threat | What stops it | Checked by |
| :--- | :--- | :--- |
| A changed model is installed | The SHA-256 is compared before the file gets its name | `test_installs_only_the_expected_model` |
| Another computer, another person or a web page asks the model | It has no port, only a socket in a folder of the person, and systemd refuses it any other address | `test_service_stays_on_this_computer` |
| A permissions file sends questions elsewhere | No address is read from it | `test_no_address_is_taken_from_the_permissions` |
| The assistant starts without a yes | No preset and no package script; the service needs the model file | `test_nothing_turns_it_on` |
| The assistant reads files you left out | `beonux-search` applies the permissions | tests in beonux-core |
| A damaged permissions file crashes it, or opens files | The defaults apply, and files stay closed | the fuzzer and its seeds |

## Not stopped yet

| Threat | Plan |
| :--- | :--- |
| A program that you started yourself asks the model | None: it can read your files as well |
| The model repeats harmful text from a file it read | The assistant never runs a command; the person decides |
