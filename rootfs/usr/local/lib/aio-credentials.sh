#!/usr/bin/env bash
# Bootstrap only. Use a separate file per internal secret and never log values.

# Read a bounded text file into the caller's local REPLY. A NUL terminator,
# short read or carriage return makes literal comparison unsafe.
aio_read_credential() {
	local path="$1" size="" LC_ALL=C
	size="$(stat -c %s -- "${path}")" || return 64
	if ((size == 0 || size > 1048576)) || IFS= read -r -n 1048577 -d '' REPLY <"${path}" || ((${#REPLY} != size)) || [[ ${REPLY} == *$'\r'* ]]; then
		echo "Invalid credential file. Restore the matching private backup." >&2
		return 64
	fi
}

# Older images ignored the template's JWT setting. Read the actual signing
# key as data, without executing runtime.env or picking a winner on conflict.
aio_previous_jwt() {
	local runtime="$1" supplied="$2" persisted="$3" line="" previous="" REPLY=""
	if [[ ${supplied} == *$'\n'* || ${supplied} == *$'\r'* ]]; then
		echo "JWT Secret must be a single line." >&2
		return 64
	fi
	[[ -e ${runtime} ]] || return 0
	aio_read_credential "${runtime}" || return 64
	# This function runs in a command substitution. Keep the comparison exact
	# even if a parent shell enabled case-insensitive pattern matching.
	shopt -u nocasematch
	if [[ ${REPLY} != *$'\n' ]]; then
		echo "Incomplete runtime.env. Restore the matching private backup." >&2
		return 64
	fi
	while IFS= read -r line; do
		[[ ${line} =~ ^[[:space:]]*(export[[:space:]]+)?AUTH_JWT_SECRET([^[:alnum:]_]|$) ]] || continue
		if [[ -n ${previous} || ${line} != AUTH_JWT_SECRET=?* ]]; then
			echo "Ambiguous signing key. Restore the matching runtime.env." >&2
			return 64
		fi
		previous="${line#*=}"
	done <<<"${REPLY}"
	if [[ -z ${previous} || (-z ${supplied} && ! ${previous} =~ ^[A-Za-z0-9_-]{32,255}$) ]]; then
		echo "Existing signing key unavailable. Restore runtime.env and the original settings." >&2
		return 64
	fi
	if [[ (-n ${supplied} && ${supplied} != "${previous}") || (-n ${persisted} && ${persisted} != "${previous}") ]]; then
		echo "JWT Secret conflicts with the previous signing key. Keep the backup and follow docs/upgrading.md before retrying." >&2
		return 64
	fi
	printf '%s' "${previous}"
}

aio_secret() {
	local path="$1" supplied="$2" cluster="$3" runtime="$4" key="$5" mode="${6-save}"
	local stored="" previous="" tmp="" entry REPLY="" LC_ALL=C
	if [[ -L ${path} || -L ${runtime} || (-e ${path} && ! -f ${path}) || (-e ${runtime} && ! -f ${runtime}) ]]; then
		echo "Verify the credential file location before starting." >&2
		return 64
	fi
	if [[ -f ${path} ]]; then
		aio_read_credential "${path}" || return 64
		stored="${REPLY%$'\n'}"
		if [[ ! ${stored} =~ ^[A-Za-z0-9_-]{32,255}$ ]]; then
			echo "Invalid persisted credential. Restore its backup." >&2
			return 64
		fi
		# Ignore inherited nocasematch for this comparison only.
		if [[ -n ${supplied} ]] && ! (shopt -u nocasematch && [[ ${supplied} == "${stored}" ]]); then
			echo "Credential override conflicts with stored value. Restore the matching settings." >&2
			return 64
		fi
	fi
	if [[ ${key} == AUTH_JWT_SECRET ]]; then
		previous="$(aio_previous_jwt "${runtime}" "${supplied}" "${stored}")" || return 64
	fi

	# Never substitute an unverified template key for missing signing state.
	# An explicit database password remains valid for a legacy database.
	if [[ -z ${stored} && -z ${previous} && (-z ${supplied} || ${key} == AUTH_JWT_SECRET) ]]; then
		if [[ -e ${runtime} || -L ${cluster} || (! -d ${cluster} && (-e ${cluster} || ${mode} != check)) ]]; then
			echo "Existing state needs its original credentials. Restore appdata and the saved template." >&2
			return 64
		fi
		for entry in "${cluster}"/* "${cluster}"/.[!.]* "${cluster}"/..?*; do
			if [[ -e ${entry} || -L ${entry} ]]; then
				echo "Database directory is not empty. Restore the original credentials." >&2
				return 64
			fi
		done
	fi
	[[ ${mode} != check ]] || return 0
	if [[ -n ${stored} || -n ${supplied} ]]; then
		printf '%s' "${stored:-${supplied}}"
		return 0
	fi
	stored="${previous}"
	if [[ -z ${stored} ]]; then
		stored="$(od -An -N32 -tx1 /dev/urandom)" || return 1
		stored="${stored//[[:space:]]/}"
		[[ ${#stored} == 64 ]] || return 1
	fi
	tmp="$(mktemp "${path}.XXXXXXXX")" || return 1
	if ! chmod 600 "${tmp}" || ! printf '%s\n' "${stored}" >"${tmp}" || ! ln "${tmp}" "${path}"; then
		rm -f "${tmp}"
		echo "Could not save credentials atomically. Verify storage permissions and hard link support." >&2
		return 1
	fi
	rm -f "${tmp}"
	printf '%s' "${stored}"
}
