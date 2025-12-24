<template>
  <div class="container mx-auto px-4 py-8">
    <!-- Header -->
    <div class="flex justify-between items-center mb-6">
      <h1 class="text-3xl font-bold">Mes résultats</h1>
    </div>

    <!-- Statistiques -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
      <div class="bg-white shadow rounded-lg p-4 text-center">
        <p class="text-sm text-gray-500">Matchs joués</p>
        <p class="text-xl font-bold">{{ stats.total_matches }}</p>
      </div>
      <div class="bg-white shadow rounded-lg p-4 text-center">
        <p class="text-sm text-gray-500">Victoires</p>
        <p class="text-xl font-bold text-green-600">{{ stats.wins }}</p>
      </div>
      <div class="bg-white shadow rounded-lg p-4 text-center">
        <p class="text-sm text-gray-500">Défaites</p>
        <p class="text-xl font-bold text-red-600">{{ stats.losses }}</p>
      </div>
      <div class="bg-white shadow rounded-lg p-4 text-center">
        <p class="text-sm text-gray-500">Taux de victoire</p>
        <p class="text-xl font-bold">{{ stats.win_rate }}%</p>
      </div>
    </div>

    <!-- Table -->
    <div class="bg-white shadow rounded-lg overflow-hidden">
      <table class="min-w-full">
        <thead class="bg-gray-100">
          <tr>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Date</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Adversaires</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Entreprise</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Score</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Résultat</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-700 uppercase">Court</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-200">
          <tr v-for="result in results" :key="result.match_id" class="hover:bg-gray-50">
            <td class="px-6 py-4 text-sm">{{ result.date }}</td>
            <td class="px-6 py-4 text-sm">{{ result.opponents.players.join(' & ') }}</td>
            <td class="px-6 py-4 text-sm">{{ result.opponents.company }}</td>
            <td class="px-6 py-4 text-sm">{{ result.score }}</td>
            <td class="px-6 py-4 text-sm">
              <span
                :class="result.result === 'VICTOIRE' ? 'bg-green-100 text-green-800 px-2 py-1 rounded font-semibold' : 'bg-red-100 text-red-800 px-2 py-1 rounded font-semibold'"
              >
                {{ result.result }}
              </span>
            </td>
            <td class="px-6 py-4 text-sm">{{ result.court_number }}</td>
          </tr>
        </tbody>
      </table>

      <div v-if="results.length === 0" class="text-center py-8 text-gray-500">
        Aucun résultat disponible
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const results = ref([])
const stats = ref({
  total_matches: 0,
  wins: 0,
  losses: 0,
  win_rate: 0
})
const loading = ref(true)

onMounted(async () => {
  try {
    const response = await axios.get('/api/v1/results/my-results')
    results.value = response.data.results
    stats.value = response.data.statistics
  } catch (error) {
    console.error("Erreur lors du chargement des résultats :", error)
  } finally {
    loading.value = false
  }
})
</script>
