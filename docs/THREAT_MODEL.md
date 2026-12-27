# Threat model (beonux-ai)

| Threat | What stops it | Checked by |
| :--- | :--- | :--- |
| A changed model is installed | The SHA-256 is compared before the file gets its name | `test_installs_only_the_expected_model` |
| Another computer asks the model | The service listens on `127.0.0.1` only | `test_service_stays_on_this_computer` |
| The assistant starts without a yes | No preset and no package script; the service needs the model file | `test_nothing_turns_it_on` |
| The assistant reads files you left out | `beonux-search` applies the permissions | tests in beonux-settings |
| A damaged permissions file crashes it | The defaults apply | the fuzzer and its seeds |

## Not stopped yet

| Threat | Plan |
| :--- | :--- |
| Another program on the computer, or a web page, asks the model | P0.21: a private socket instead of a port |
| A damaged permissions file turns a refusal back into a yes | P0.21: stop with a message |
| An address outside this computer in the permissions file | P0.21: refuse it while `offline_only` is on |
| The model repeats harmful text from a file it read | The assistant never runs a command; the person decides |

P0.21 is in the [Beonux plan](https://github.com/beonux/beonux-core/blob/feat/v0.0.1/docs/IMPLEMENTATION-PLAN.md).
