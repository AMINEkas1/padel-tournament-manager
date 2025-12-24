<template>
  <div class="bg-white rounded-lg shadow-lg p-6">
    <h2 class="text-2xl font-bold mb-6 flex items-center gap-2">
      Ajouter un match
    </h2>

    <form @submit.prevent="submitMatch" class="space-y-4">
      <!-- Date -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">Date *</label>
        <input type="date" v-model="form.date" required :min="today"
               class="w-full border rounded px-3 py-2 focus:ring focus:ring-blue-200" />
      </div>

      <!-- Heure -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">Heure *</label>
        <input type="time" v-model="form.time" required
               class="w-full border rounded px-3 py-2 focus:ring focus:ring-blue-200" />
      </div>

      <!-- Court -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">Piste *</label>
        <select v-model="form.court_number" required
                class="w-full border rounded px-3 py-2 focus:ring focus:ring-blue-200">
          <option disabled value="">Sélectionner une piste</option>
          <option v-for="n in 10" :key="n" :value="n">Piste {{ n }}</option>
        </select>
      </div>

      <!-- Équipe 1 -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">Équipe 1 *</label>
        <select v-model="form.team1_id" required
                class="w-full border rounded px-3 py-2 focus:ring focus:ring-blue-200">
          <option disabled value="">Sélectionner</option>
          <option v-for="team in teamOptions" :key="team.id" :value="team.id">
            {{ team.label }}
          </option>
        </select>
      </div>

      <!-- Équipe 2 -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">Équipe 2 *</label>
        <select v-model="form.team2_id" required
                class="w-full border rounded px-3 py-2 focus:ring focus:ring-blue-200">
          <option disabled value="">Sélectionner</option>
          <option v-for="team in teamOptions" :key="team.id" :value="team.id"
                  :disabled="Number(form.team1_id) === team.id">
            {{ team.label }}
          </option>
        </select>
      </div>

      <!-- Scores -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">Score Équipe 1</label>
          <input v-model="form.score_team1" placeholder="Ex: 6-4, 3-6, 7-5"
                 class="w-full border rounded px-3 py-2 focus:ring focus:ring-blue-200" />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">Score Équipe 2</label>
          <input v-model="form.score_team2" placeholder="Ex: 4-6, 6-3, 5-7"
                 class="w-full border rounded px-3 py-2 focus:ring focus:ring-blue-200" />
        </div>
      </div>

      <!-- Chargement / vide -->
      <div v-if="loading" class="text-sm text-gray-500">Chargement des équipes...</div>
      <div v-else-if="!loading && teamOptions.length === 0" class="text-sm text-red-600">
        Aucune équipe disponible. Crée d’abord des équipes dans la page dédiée.
      </div>

      <!-- Erreur -->
      <div v-if="error" class="p-3 bg-red-50 border border-red-200 rounded-lg">
        <p class="text-red-800 text-sm">{{ error }}</p>
      </div>

      <!-- Actions -->
      <div class="flex justify-end space-x-3 pt-4">
        <button type="button" @click="emit('close')"
                class="px-4 py-2 border rounded hover:bg-gray-100">
          Annuler
        </button>
        <button type="submit"
                class="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
                :disabled="submitting">
          {{ submitting ? 'Enregistrement...' : 'Ajouter' }}
        </button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '@/services/api'

const emit = defineEmits(['close', 'match-added'])

const form = ref({
  date: '',
  time: '',
  court_number: '',
  team1_id: '',
  team2_id: '',
  event_id: 1,
  score_team1: '',
  score_team2: '',
  status: 'A_VENIR',
})

const teams = ref([])
const loading = ref(false)
const submitting = ref(false)
const error = ref('')
const today = new Date().toISOString().split('T')[0]

// ✅ Ici company est une string, donc on l’affiche directement
const teamOptions = computed(() =>
  (teams.value ?? []).map(t => ({
    id: Number(t.id),
    label: `${t.player1?.first_name ?? ''} ${t.player1?.last_name ?? ''} & ${t.player2?.first_name ?? ''} ${t.player2?.last_name ?? ''} (${t.company ?? '—'})`
  }))
)

const loadTeams = async () => {
  loading.value = true
  error.value = ''
  try {
    // ✅ Correction : ne pas doubler /api/v1
    const { data } = await api.get('/teams')
    if (!data || data.length === 0) {
      error.value = "Aucune équipe disponible. Crée d’abord des équipes dans la page dédiée."
    }
    teams.value = data
  } catch (e) {
    console.error("Erreur chargement équipes:", e.response?.data || e.message)
    error.value = e.response?.data?.detail || 'Erreur lors du chargement des équipes'
  } finally {
    loading.value = false
  }
}

const normalizeId = (val) => {
  if (val === '' || val === null || val === undefined) return null
  return Number(val)
}

const submitMatch = async () => {
  error.value = ''
  submitting.value = true

  const payload = {
    date: form.value.date,
    time: form.value.time,
    court_number: normalizeId(form.value.court_number),
    team1_id: normalizeId(form.value.team1_id),
    team2_id: normalizeId(form.value.team2_id),
    event_id: normalizeId(form.value.event_id),
    score_team1: form.value.score_team1 || null,
    score_team2: form.value.score_team2 || null,
    status: form.value.status,
  }

  if (payload.team1_id === null || payload.team2_id === null) {
    error.value = 'Les deux équipes sont obligatoires'
    submitting.value = false
    return
  }
  if (payload.team1_id === payload.team2_id) {
    error.value = 'Les deux équipes doivent être différentes'
    submitting.value = false
    return
  }
  if (payload.status === 'TERMINE' && (!payload.score_team1 || !payload.score_team2)) {
    error.value = 'Les scores sont obligatoires pour un match terminé'
    submitting.value = false
    return
  }

  try {
    await api.post('/match/matches', payload) // ✅ idem ici, baseURL déjà contient /api/v1
    form.value = {
      date: '',
      time: '',
      court_number: '',
      team1_id: '',
      team2_id: '',
      event_id: 1,
      score_team1: '',
      score_team2: '',
      status: 'A_VENIR',
    }
    emit('match-added')
    emit('close')
  } catch (e) {
    console.error('Erreur backend:', e.response?.data || e.message)
    error.value = e.response?.data?.detail || "Erreur lors de l'ajout du match"
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadTeams()
})
</script>
