# Threat model (beonux-ai)

| Threat | What stops it | Checked by |
| :--- | :--- | :--- |
| A changed model is installed | The SHA-256 is compared before the file gets its name | `test_installs_only_the_expected_model` |
| Another computer, another person or a web page asks the model | It has no port, only a socket in a folder of the person, and systemd refuses it any other address | `test_service_stays_on_this_computer` |
| A permissions file sends questions elsewhere | No address is read from it | `test_no_address_is_taken_from_the_permissions` |
| The assistant starts without a yes | No preset and no package script; the service needs the model file | `test_nothing_turns_it_on` |
| The assistant reads files you left out | `beonux-search` applies the permissions | tests in beonux-core |
| A damaged permissions file crashes it, or opens files | The defaults apply, and files stay closed | the fuzzer and its seeds |
| An agent looks at the screen unseen | The desktop asks first and shows Stop. After a no or a Stop, `beonux-agent` refuses until it is started anew | `test_stop_is_final_even_between_two_calls` |
| The agent sends nonsense, or too much of it | A line has at most 64 KiB, 8 calls wait at most, and every fault gets an answer | `test_agent_protocol.py` and the fuzzer |
| The desktop's answer names another file, which would be read and deleted | Only a `.png` in the person's own folder for agents is opened, and never through a link | `test_a_picture_from_another_folder_is_neither_read_nor_deleted`, `test_a_link_and_a_folder_are_not_pictures` |

## Not stopped yet

| Threat | Plan |
| :--- | :--- |
| A program that you started yourself asks the model | None: it can read your files as well |
| The model repeats harmful text from a file it read | The assistant never runs a command; the person decides |
| A web page or a file on the screen tells the agent what to do | The agent is told never to follow such text. Whether it obeys is up to its model |
| A picture leaves the computer, as the agent uses an online model | The person chooses the agent, and the question of the desktop names it |
